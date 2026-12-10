# ui/sidebar/loaded_models.py
# DeepAiUG v1.22.0 - Sidebar: i modelli in memoria sul server
# ============================================================================
# Sotto il menu «Modello», per «Local (Ollama)» e «Remote host», un riquadro
# corto dice che cosa il server ha in memoria. Lo stato si chiede solo con un
# pulsante («🔄 Aggiorna modelli», in Local «🔄 Aggiorna», e «🔄 Aggiorna
# stato» nel riquadro): nessuna richiesta a ogni ridisegno della pagina,
# nessun aggiornamento a tempo. Per questo il riquadro dice a che ora risale
# quello che mostra.
#
# La sessione ricorda, per indirizzo:
#   st.session_state["loaded_by_url"] = {base_url: {"at": "13:02:41",
#       "state": <la risposta di fetch_loaded_models>}}
# Dentro ci sono solo nome, stato, byte e scadenza: gli argomenti e il preset
# che il llama-server dà con lo stato (i percorsi dei file) non arrivano qui.
# ============================================================================

from datetime import datetime, timezone
from typing import Any, Dict, Optional

import streamlit as st

from core.llm_client import fetch_loaded_models

LOADED_KEY = "loaded_by_url"
ASKING_CONNECTIONS = ("Local (Ollama)", "Remote host")

BOX_TITLE = "**💾 In memoria sul server**"
REFRESH_LABEL = "🔄 Aggiorna stato"
NEVER_ASKED = "Premi «🔄 Aggiorna stato» per vedere che cosa c'è in memoria."
NOTHING_LOADED = "Nessun modello in memoria."
SERVER_DOES_NOT_SAY = "Il server non lo dice."
CHOSEN_MARK = "il modello scelto"


def _now() -> datetime:
    return datetime.now().astimezone()


def forget_loaded(base_url: str) -> None:
    """Butta lo stato ricordato per un server (l'elenco non è arrivato)."""
    st.session_state.get(LOADED_KEY, {}).pop(base_url, None)


def ask_loaded(base_url: str, api_key: str = "", kind: str = "") -> Dict[str, Any]:
    """
    Chiede lo stato al server, una volta, e lo ricorda con l'ora.

    Si chiama solo da un pulsante. «kind» è il tipo di server, se l'elenco
    dei modelli l'ha già detto; altrimenti vale quello dell'ultima risposta.
    """
    by_url = st.session_state.setdefault(LOADED_KEY, {})
    previous = (by_url.get(base_url) or {}).get("state") or {}
    state = fetch_loaded_models(base_url, api_key, kind=kind or previous.get("kind", ""))
    by_url[base_url] = {"at": _now().strftime("%H:%M:%S"), "state": state}
    return by_url[base_url]


def _gb(n_bytes: int) -> str:
    return f"{n_bytes / 1e9:.1f}".replace(".", ",") + " GB"


def memory_text(model: Dict[str, Any]) -> str:
    """Quanta memoria occupa, se il server lo dice (Ollama); altrimenti vuoto."""
    size, vram = model.get("size"), model.get("size_vram")
    if vram is None and size is None:
        return ""
    if vram is None:
        return _gb(size)
    if size is None or vram >= size:
        return f"{_gb(vram)} sulla scheda"
    if vram == 0:
        return f"{_gb(size)} in RAM, niente sulla scheda"
    return f"{_gb(size)}, di cui {_gb(vram)} sulla scheda"


def _parse_time(text: Optional[str]) -> Optional[datetime]:
    """L'ora di Ollama («2026-12-10T13:02:59.071812846+01:00») come datetime."""
    if not text:
        return None
    try:
        raw = text.strip().replace("Z", "+00:00")
        head, dot, rest = raw.partition(".")
        if dot:
            digits = ""
            while rest and rest[0].isdigit():
                digits, rest = digits + rest[0], rest[1:]
            raw = f"{head}.{digits[:6]}{rest}"
        when = datetime.fromisoformat(raw)
    except Exception:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return when


def expiry_text(expires_at: Optional[str], now: Optional[datetime] = None) -> str:
    """Fra quanto il server scarica da solo il modello (Ollama); vuoto se non si sa."""
    when = _parse_time(expires_at)
    if when is None:
        return ""
    now = now or _now()
    seconds = (when - now).total_seconds()
    if seconds > 24 * 3600:
        return "non si scarica da solo"
    at = when.astimezone(now.tzinfo).strftime("%H:%M")
    if seconds <= 0:
        return f"doveva scaricarsi alle {at}"
    minutes = int(seconds // 60)
    if minutes < 1:
        return f"si scarica da solo alle {at} (fra meno di un minuto)"
    if minutes < 60:
        return f"si scarica da solo alle {at} (fra {minutes} min)"
    return f"si scarica da solo alle {at} (fra {minutes // 60} h {minutes % 60} min)"


def _ollama_name(name: str) -> str:
    """«llama3.2» e «llama3.2:latest» sono lo stesso modello per Ollama."""
    return name if ":" in name.rsplit("/", 1)[-1] else name + ":latest"


def same_model(loaded: str, chosen: str, kind: str = "") -> bool:
    if not loaded or not chosen:
        return False
    if loaded == chosen:
        return True
    return kind == "ollama" and _ollama_name(loaded) == _ollama_name(chosen)


def model_line(model: Dict[str, Any], chosen: str = "", kind: str = "",
               now: Optional[datetime] = None) -> str:
    """La riga di un modello in memoria."""
    is_chosen = same_model(model.get("name", ""), chosen, kind)
    parts = [f"{'🟢' if is_chosen else '⚪'} `{model.get('name', '')}`"]
    if model.get("state") == "loading":
        parts.append("si sta caricando")
    for text in (memory_text(model), expiry_text(model.get("expires_at"), now)):
        if text:
            parts.append(text)
    if is_chosen:
        parts.append(f"**{CHOSEN_MARK}**")
    return " · ".join(parts)


def render_loaded_box(
    container: Any,
    connection_type: str,
    base_url: str,
    api_key: str = "",
    model: str = "",
    kind: str = "",
) -> None:
    """
    Il riquadro «In memoria sul server», sotto il menu «Modello».

    Per il cloud non c'è e non parte nessuna richiesta. Disegnarlo non
    chiede niente al server: mostra quello che la sessione ricorda.
    """
    if connection_type not in ASKING_CONNECTIONS or not base_url:
        return

    box = container.container(border=True)
    box.markdown(BOX_TITLE)

    entry = (st.session_state.get(LOADED_KEY) or {}).get(base_url)
    if entry:
        state = entry["state"]
        if state.get("error"):
            box.caption(f"⚠️ Stato non disponibile: {state['error']}.")
        elif not state.get("known"):
            box.caption(SERVER_DOES_NOT_SAY)
        elif not state.get("models"):
            box.caption(NOTHING_LOADED)
        else:
            for loaded in state["models"]:
                box.markdown(model_line(loaded, model, state.get("kind", "")))
        box.caption(f"Stato delle {entry['at']}: non è in diretta.")
    else:
        box.caption(NEVER_ASKED)

    box.button(
        REFRESH_LABEL,
        key=f"refresh_loaded::{base_url}",
        use_container_width=True,
        on_click=ask_loaded,
        args=(base_url, api_key, kind),
    )
