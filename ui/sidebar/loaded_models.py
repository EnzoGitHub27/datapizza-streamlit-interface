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
#
# Accanto a ogni modello in memoria c'è «Scarica dalla memoria»: senza
# conferma, perché il modello si ricarica da solo alla domanda dopo. Dopo lo
# sgancio lo stato si richiede una volta, e il riquadro dice com'è andata
# («outcome», accanto ad «at» e «state»). Solo scaricare dalla memoria: niente
# «carica», niente cancellazione di file.
#
# L'altra voce della stessa macchina. Se in remote_servers.yaml c'è un'altra
# voce con lo stesso «host» e un'altra porta (da noi «Ollama · P6000» e
# «Unsloth · P6000»), i due server si dividono la stessa scheda. Quando si
# chiede lo stato lo si chiede anche a lei, con un tempo massimo più corto e
# senza chiave (la chiave scritta è quella del server scelto), e il riquadro
# dice se ha un modello in memoria. È un avviso: la domanda non si blocca.
# In «Local» e con un indirizzo scritto a mano non c'è.
# ============================================================================

import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence

import streamlit as st

from core.llm_client import fetch_loaded_models, unload_model

LOADED_KEY = "loaded_by_url"
ASKING_CONNECTIONS = ("Local (Ollama)", "Remote host")

BOX_TITLE = "**💾 In memoria sul server**"
REFRESH_LABEL = "🔄 Aggiorna stato"
NEVER_ASKED = "Premi «🔄 Aggiorna stato» per vedere che cosa c'è in memoria."
NOTHING_LOADED = "Nessun modello in memoria."
SERVER_DOES_NOT_SAY = "Il server non lo dice."
CHOSEN_MARK = "il modello scelto"
UNLOAD_LABEL = "Scarica dalla memoria"
UNLOAD_WARNING = "Se qualcun altro lo sta usando, la sua risposta si interrompe."
SIBLING_TIMEOUT_S = 3
# Subito dopo lo sgancio un llama-server può dire ancora «loaded» per un
# attimo (visto sulla Precision il 10/12/2026): se il modello risulta ancora
# in memoria lo stato si rilegge, dopo queste attese, prima di dirlo.
UNLOAD_RECHECK_WAITS_S = (1.0, 2.0)


def _now() -> datetime:
    return datetime.now().astimezone()


def forget_loaded(base_url: str) -> None:
    """Butta lo stato ricordato per un server (l'elenco non è arrivato)."""
    st.session_state.get(LOADED_KEY, {}).pop(base_url, None)


def server_url(server: Dict[str, Any]) -> str:
    """L'indirizzo che l'app chiama per una voce di remote_servers.yaml."""
    return f"http://{server.get('host', 'localhost')}:{server.get('port', 11434)}/v1"


def sibling_servers(servers: Optional[Sequence[Dict[str, Any]]], base_url: str) -> List[Dict[str, str]]:
    """
    Le altre voci di remote_servers.yaml sulla stessa macchina del server
    scelto: stesso «host», un'altra porta. Nessun campo nuovo nel file.

    Returns:
        [{"label": il nome della voce, "url": il suo indirizzo}], vuoto se
        il server scelto non è una voce del file o non ha sorelle.
    """
    servers = [s for s in (servers or []) if isinstance(s, dict)]
    mine = next((s for s in servers if server_url(s) == base_url), None)
    if mine is None:
        return []
    host = str(mine.get("host", "localhost")).strip().lower()
    siblings, seen = [], {base_url}
    for other in servers:
        url = server_url(other)
        if url in seen or str(other.get("host", "localhost")).strip().lower() != host:
            continue
        seen.add(url)
        siblings.append({"label": str(other.get("name") or other.get("id") or url), "url": url})
    return siblings


def _known_kind(url: str, previous: Optional[Dict[str, Any]] = None) -> str:
    """Il tipo di un server, se la sessione lo sa già (dall'elenco o dallo stato)."""
    listed = (st.session_state.get("models_remote_by_url") or {}).get(url) or {}
    return listed.get("kind") or ((previous or {}).get("state") or {}).get("kind", "")


def ask_loaded(
    base_url: str,
    api_key: str = "",
    kind: str = "",
    siblings: Sequence[Dict[str, str]] = (),
) -> Dict[str, Any]:
    """
    Chiede lo stato al server, una volta, e lo ricorda con l'ora.

    Si chiama solo da un pulsante. «kind» è il tipo di server, se l'elenco
    dei modelli l'ha già detto; altrimenti vale quello dell'ultima risposta.
    «siblings» sono le altre voci della stessa macchina (sibling_servers):
    una richiesta in più ciascuna, corta e senza chiave.
    """
    by_url = st.session_state.setdefault(LOADED_KEY, {})
    previous = by_url.get(base_url) or {}
    state = fetch_loaded_models(
        base_url, api_key, kind=kind or (previous.get("state") or {}).get("kind", ""))
    before = {s["url"]: s for s in previous.get("siblings") or []}
    asked = []
    for sibling in siblings:
        url = sibling["url"]
        asked.append({
            "label": sibling["label"], "url": url,
            "state": fetch_loaded_models(
                url, "", kind=_known_kind(url, before.get(url)), timeout=SIBLING_TIMEOUT_S),
        })
    by_url[base_url] = {"at": _now().strftime("%H:%M:%S"), "state": state, "siblings": asked}
    return by_url[base_url]


def _pause(seconds: float) -> None:
    time.sleep(seconds)


def _still_loaded(state: Dict[str, Any], name: str) -> bool:
    return any(same_model(m.get("name", ""), name, state.get("kind", ""))
               for m in state.get("models") or [])


def do_unload(
    base_url: str,
    name: str,
    kind: str,
    api_key: str = "",
    siblings: Sequence[Dict[str, str]] = (),
    target_url: str = "",
) -> Dict[str, Any]:
    """
    Il pulsante «Scarica dalla memoria»: manda il comando al server, poi
    richiede lo stato una volta e scrive com'è andata.

    «target_url» è l'altra voce della stessa macchina, quando il modello è
    lì: il comando va a lei (senza chiave), lo stato si richiede a tutti.
    «kind» è il tipo del server che riceve il comando.
    """
    on_sibling = bool(target_url) and target_url != base_url

    def read_state():
        if on_sibling:
            entry = ask_loaded(base_url, api_key, "", siblings)
            return entry, next(
                (s["state"] for s in entry["siblings"] if s["url"] == target_url),
                {"known": False, "error": "", "models": []})
        entry = ask_loaded(base_url, api_key, kind, siblings)
        return entry, entry["state"]

    result = unload_model(target_url if on_sibling else base_url, name, kind,
                          "" if on_sibling else api_key)
    entry, state = read_state()
    for wait in UNLOAD_RECHECK_WAITS_S:
        if not (result["ok"] and _still_loaded(state, name)):
            break
        _pause(wait)
        entry, state = read_state()
    if not result["ok"]:
        outcome = {"ok": False, "text": f"⚠️ `{name}` non scaricato: {result['error']}."}
    elif state.get("error") or not state.get("known"):
        outcome = {"ok": True, "text": f"✅ Il server ha accettato di scaricare `{name}`, "
                                       "ma lo stato di adesso non si legge."}
    elif _still_loaded(state, name):
        outcome = {"ok": False, "text": f"⚠️ Il server ha accettato il comando, ma `{name}` "
                                        "risulta ancora in memoria: aggiorna lo stato fra poco."}
    else:
        outcome = {"ok": True, "text": f"✅ `{name}` scaricato dalla memoria."}
    entry["outcome"] = outcome
    return entry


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


def sibling_memory_text(model: Dict[str, Any]) -> str:
    """«llama3.2:latest (6,0 GB)»: il nome e, se il server lo dice, i GB."""
    size = model.get("size_vram") if model.get("size_vram") is not None else model.get("size")
    return f"`{model.get('name', '')}`" + (f" ({_gb(size)})" if size is not None else "")


def sibling_line(sibling: Dict[str, Any]) -> str:
    """La riga dell'altra voce della stessa macchina."""
    label, state = sibling["label"], sibling["state"]
    if state.get("error"):
        return f"Sulla stessa macchina, «{label}» non risponde."
    if not state.get("known"):
        return f"Sulla stessa macchina, «{label}» non dice che cosa ha in memoria."
    if not state.get("models"):
        return f"Sulla stessa macchina, «{label}» non ha modelli in memoria."
    names = ", ".join(sibling_memory_text(m) for m in state["models"])
    return f"⚠️ Sulla stessa macchina, «{label}» ha in memoria {names}"


def render_loaded_box(
    container: Any,
    connection_type: str,
    base_url: str,
    api_key: str = "",
    model: str = "",
    kind: str = "",
    siblings: Sequence[Dict[str, str]] = (),
) -> None:
    """
    Il riquadro «In memoria sul server», sotto il menu «Modello».

    Per il cloud non c'è e non parte nessuna richiesta. Disegnarlo non
    chiede niente al server: mostra quello che la sessione ricorda.
    «siblings»: le altre voci della stessa macchina (sibling_servers).
    """
    if connection_type not in ASKING_CONNECTIONS or not base_url:
        return

    box = container.container(border=True)
    box.markdown(BOX_TITLE)

    entry = (st.session_state.get(LOADED_KEY) or {}).get(base_url)
    if entry:
        state = entry["state"]
        buttons = 0
        if entry.get("outcome"):
            box.caption(entry["outcome"]["text"])
        if state.get("error"):
            box.caption(f"⚠️ Stato non disponibile: {state['error']}.")
        elif not state.get("known"):
            box.markdown(SERVER_DOES_NOT_SAY)
        elif not state.get("models"):
            box.markdown(NOTHING_LOADED)
        else:
            for loaded in state["models"]:
                box.markdown(model_line(loaded, model, state.get("kind", "")))
                box.button(
                    UNLOAD_LABEL,
                    key=f"unload::{base_url}::{loaded['name']}",
                    use_container_width=True,
                    on_click=do_unload,
                    args=(base_url, loaded["name"], state.get("kind", ""), api_key, siblings),
                )
                buttons += 1
        for sibling in entry.get("siblings") or []:
            sibling_state = sibling["state"]
            loaded_there = (sibling_state.get("models") or []) if sibling_state.get("known") else []
            if not loaded_there:
                box.caption(sibling_line(sibling))
                continue
            box.markdown(sibling_line(sibling))
            for loaded in loaded_there:
                label = (UNLOAD_LABEL if len(loaded_there) == 1
                         else f"{UNLOAD_LABEL}: {loaded['name']}")
                box.button(
                    label,
                    key=f"unload::{sibling['url']}::{loaded['name']}",
                    use_container_width=True,
                    on_click=do_unload,
                    args=(base_url, loaded["name"], sibling_state.get("kind", ""), api_key,
                          siblings, sibling["url"]),
                )
                buttons += 1
        if buttons:
            box.caption(UNLOAD_WARNING)
        box.caption(f"Stato delle {entry['at']}: non è in diretta.")
    else:
        box.caption(NEVER_ASKED)

    box.button(
        REFRESH_LABEL,
        key=f"refresh_loaded::{base_url}",
        use_container_width=True,
        on_click=ask_loaded,
        args=(base_url, api_key, kind, siblings),
    )
