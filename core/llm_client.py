# core/llm_client.py
# DeepAiUG v1.4.0 - Client LLM
# ============================================================================

import subprocess
from typing import List, Any, Dict, Optional
from urllib.parse import urlparse

import requests

from core.url_validator import is_blocked, BlockedURLError

from datapizza.clients import ClientFactory
from datapizza.clients.factory import Provider
from datapizza.clients.openai_like import OpenAILikeClient
from datapizza.type import Media, MediaBlock


def get_local_ollama_models() -> List[str]:
    """
    Recupera lista modelli Ollama installati localmente.
    
    Esegue 'ollama list' e parsa l'output.
    
    Returns:
        Lista di nomi modelli disponibili
    """
    try:
        proc = subprocess.run(
            ["ollama", "list"], 
            capture_output=True, 
            text=True, 
            check=True, 
            timeout=5
        )
        lines = proc.stdout.splitlines()
        models = []
        
        for line in lines:
            s = line.strip()
            # Salta righe vuote, header e separatori
            if not s or s.upper().startswith("NAME") or set(s) <= set("- "):
                continue
            parts = s.split()
            if parts:
                models.append(parts[0])
        
        return models

    except Exception:
        return []


LOCAL_MODELS_TIMEOUT_S = 5


def fetch_local_models(
    base_url: str,
    timeout: float = LOCAL_MODELS_TIMEOUT_S,
    session: Any = None,
    fallback: Any = None,
) -> Dict[str, Any]:
    """
    L'elenco dei modelli di «Local (Ollama)» (v1.22.0): via HTTP a /api/tags
    del Base URL, con «ollama list» come ripiego se la richiesta non riesce.

    Via HTTP arrivano anche le «capabilities» (chi legge le immagini), e
    l'elenco non dipende dal comando «ollama» nel PATH.

    Args:
        fallback: la funzione del ripiego (di serie get_local_ollama_models)

    Returns:
        {"models": [...], "kind": "ollama" | "openai" | "", "vision": {...},
         "chat": {...}, "source": "http" | "ollama list"}
    """
    fetched = fetch_remote_models(base_url, timeout=timeout, session=session)
    if fetched["models"]:
        return {"models": fetched["models"], "kind": fetched["kind"],
                "vision": fetched.get("vision") or {},
                "chat": fetched.get("chat") or {}, "source": "http"}
    names = (fallback or get_local_ollama_models)()
    return {"models": names, "kind": "", "vision": {}, "chat": {}, "source": "ollama list"}


# 🆕 v1.20.0 — l'elenco dei modelli di un Remote host, anche se non è Ollama.
# Prima /api/tags (Ollama: una chiamata sola, come dalla 1.4.0); se il server
# non è Ollama (404, un altro codice, una risposta che non è l'elenco di
# Ollama), /v1/models, che è l'elenco di un server compatibile con OpenAI
# (llama-server, LM Studio, vLLM): {"data": [{"id": "..."}]}.
MODELS_TIMEOUT_S = 10
_MANUAL_HINT = "Scrivi il nome del modello a mano."


def _server_root(base_url: str) -> str:
    """L'indirizzo del server senza il «/v1» finale."""
    root = (base_url or "").strip().rstrip("/")
    if root.endswith("/v1"):
        root = root[:-3].rstrip("/")
    return root


def _host_label(url: str) -> str:
    try:
        return urlparse(url).netloc or url
    except Exception:
        return url


def _names_from(data: Any, list_key: str, name_key: str) -> Optional[List[str]]:
    """I nomi dell'elenco, o None se la risposta non ha la forma attesa."""
    if not isinstance(data, dict) or not isinstance(data.get(list_key), list):
        return None
    names = []
    for item in data[list_key]:
        if isinstance(item, dict) and isinstance(item.get(name_key), str) and item[name_key]:
            names.append(item[name_key])
    return names


def fetch_remote_models(
    base_url: str,
    api_key: str = "",
    timeout: float = MODELS_TIMEOUT_S,
    session: Any = None,
) -> Dict[str, Any]:
    """
    Chiede l'elenco dei modelli a un Remote host (v1.20.0).

    Args:
        base_url: URL completo del server (es. "http://192.168.1.10:11434/v1")
        api_key: la chiave del server, se ne ha una («Authorization: Bearer …»)
        timeout: secondi d'attesa per ogni chiamata
        session: chi fa le richieste (requests di serie; nei test, una finta)

    Returns:
        {"models": [...], "kind": "ollama" | "openai" | "", "error": "...",
         "vision": {nome: True | False}, "chat": {nome: True | False}}
        «error» è una riga per l'utente, vuota se l'elenco è arrivato.
        «vision» (v1.21.0) dice, per i modelli di cui il server lo dichiara
        nell'elenco, se accettano le immagini: «architecture.input_modalities»
        in /v1/models, «capabilities» in /api/tags (v1.22.0). Un Ollama che
        nell'elenco non lo dà lascia il dizionario vuoto (vedi
        fetch_model_vision).
        «chat» (v1.22.0) dice, per i modelli di un Ollama che porta
        «capabilities», se rispondono alle domande («completion»).
        Non solleva eccezioni.
    """
    http = session or requests
    root = _server_root(base_url)
    where = _host_label(root)
    kwargs: Dict[str, Any] = {"timeout": timeout}
    if api_key:
        kwargs["headers"] = {"Authorization": f"Bearer {api_key}"}

    def fail(reason: str) -> Dict[str, Any]:
        return {"models": [], "kind": "", "vision": {}, "chat": {},
                "error": f"Elenco dei modelli non disponibile: {reason}. {_MANUAL_HINT}"}

    steps = (
        ("ollama", root + "/api/tags", "models", "name"),
        ("openai", root + "/v1/models", "data", "id"),
    )
    codes = []
    for kind, url, list_key, name_key in steps:
        # H1b: blocco SSRF verso endpoint metadati cloud, per ogni chiamata
        blocked, reason = is_blocked(url)
        if blocked:
            print(f"⚠️ Richiesta non eseguita verso {url}: {reason}")
            return fail(f"indirizzo bloccato per sicurezza ({reason})")
        try:
            response = http.get(url, **kwargs)
        except requests.Timeout:
            return fail(f"{where} non ha risposto entro {timeout:g} secondi")
        except requests.RequestException as e:
            # server spento o indirizzo sbagliato: la seconda chiamata
            # andrebbe allo stesso posto, non si fa
            print(f"⚠️ Errore recupero modelli remoti da {base_url}: {e}")
            return fail(f"{where} non risponde (server spento o indirizzo sbagliato)")

        names = None
        data = None
        if response.status_code == 200:
            try:
                data = response.json()
                names = _names_from(data, list_key, name_key)
            except Exception:
                names = None
        if names is not None:
            if not names:
                return {"models": [], "kind": kind, "vision": {}, "chat": {},
                        "error": f"Il server {where} risponde, ma non elenca nessun modello. "
                                 f"{_MANUAL_HINT}"}
            # v1.21.0 — dalla stessa risposta, chi accetta le immagini
            # v1.22.0 — anche Ollama, quando l'elenco porta «capabilities»
            vision = (_vision_from_openai_list(data) if kind == "openai"
                      else _vision_from_ollama_list(data))
            # v1.22.0 — e chi risponde alle domande («completion»): solo
            # Ollama lo dice; serve a non proporre un modello di embedding
            chat = _chat_from_ollama_list(data) if kind == "ollama" else {}
            return {"models": names, "kind": kind, "error": "", "vision": vision, "chat": chat}
        codes.append(response.status_code)

    refused = next((c for c in codes if c in (401, 403)), None)
    if refused:
        if api_key:
            return fail(f"{where} ha rifiutato la chiave ({refused})")
        return fail(f"{where} chiede una chiave ({refused}): scrivila in «API Key»")
    if codes[-1] == 200:
        return fail(f"{where} ha risposto a /v1/models con un elenco che non si legge")
    return fail(
        f"{where} ha risposto {codes[0]} a /api/tags e {codes[1]} a /v1/models: "
        "non è Ollama né un server compatibile con OpenAI, o l'indirizzo è sbagliato"
    )


# 🆕 v1.21.0 — le immagini: chiederlo al server invece che al nome.
#   llama-server (e chi lo imita): in /v1/models ogni voce può avere
#       "architecture": {"input_modalities": ["text", "image", ...]}
#   Ollama: "capabilities": [..., "vision"] già in /api/tags (v1.22.0); per
#       un Ollama che nell'elenco non lo dà, POST /api/show {"model": nome}
# Tre risposte: True, False, None. None vuol dire «non si sa» (il server non
# lo dice, è spento, la risposta non si legge): lì decide chi chiama, con
# l'elenco dei nomi di sempre (VISION_MODEL_PATTERNS).
VISION_TIMEOUT_S = 5


def _vision_from_openai_list(data: Any) -> Dict[str, bool]:
    """Da /v1/models: {nome: accetta le immagini}, solo per chi lo dichiara."""
    vision: Dict[str, bool] = {}
    items = data.get("data") if isinstance(data, dict) else None
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            continue
        architecture = item.get("architecture")
        modalities = architecture.get("input_modalities") if isinstance(architecture, dict) else None
        if isinstance(modalities, list):
            vision[item["id"]] = "image" in modalities
    return vision


def _vision_from_ollama_list(data: Any) -> Dict[str, bool]:
    """Da /api/tags (v1.22.0): {nome: accetta le immagini}, solo per i modelli
    che nell'elenco portano «capabilities». Un Ollama che non lo dà: vuoto,
    e si chiede /api/show (fetch_model_vision)."""
    vision: Dict[str, bool] = {}
    items = data.get("models") if isinstance(data, dict) else None
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            continue
        capabilities = item.get("capabilities")
        if isinstance(capabilities, list):
            vision[item["name"]] = "vision" in capabilities
    return vision


def _chat_from_ollama_list(data: Any) -> Dict[str, bool]:
    """Da /api/tags (v1.22.0): {nome: risponde alle domande}, cioè se fra le
    «capabilities» c'è «completion». Solo per i modelli che le portano: un
    modello di embedding ha «embedding» e non «completion»."""
    chat: Dict[str, bool] = {}
    items = data.get("models") if isinstance(data, dict) else None
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            continue
        capabilities = item.get("capabilities")
        if isinstance(capabilities, list):
            chat[item["name"]] = "completion" in capabilities
    return chat


def first_chat_index(models: List[str], chat: Optional[Dict[str, bool]]) -> int:
    """
    Da quale voce parte il menu «Modello» quando l'utente non ha ancora
    scelto (v1.22.0): il primo modello che dichiara «completion». Se
    l'elenco non lo dice per nessuno, o nessuno lo dichiara, il primo.
    L'elenco e il suo ordine non cambiano.
    """
    chat = chat or {}
    return next((i for i, name in enumerate(models) if chat.get(name) is True), 0)


def fetch_model_vision(
    base_url: str,
    model: str,
    api_key: str = "",
    timeout: float = VISION_TIMEOUT_S,
    session: Any = None,
) -> Optional[bool]:
    """
    Chiede a Ollama se un modello accetta le immagini (v1.21.0).

    Una richiesta sola, per il modello dato: POST /api/show, campo
    «capabilities». Stesso blocco SSRF e stessa chiave dell'elenco.

    Returns:
        True se fra le capacità c'è «vision», False se non c'è, None se non
        si sa (indirizzo bloccato, server spento o che non è Ollama, errore,
        risposta senza «capabilities»). Non solleva eccezioni.
    """
    if not model:
        return None
    url = _server_root(base_url) + "/api/show"
    blocked, reason = is_blocked(url)
    if blocked:
        print(f"⚠️ Richiesta non eseguita verso {url}: {reason}")
        return None
    kwargs: Dict[str, Any] = {"json": {"model": model}, "timeout": timeout}
    if api_key:
        kwargs["headers"] = {"Authorization": f"Bearer {api_key}"}
    try:
        response = (session or requests).post(url, **kwargs)
        if response.status_code != 200:
            return None
        capabilities = response.json().get("capabilities")
    except Exception:
        return None
    if not isinstance(capabilities, list):
        return None
    return "vision" in capabilities


# 🆕 v1.22.0 — che cosa c'è in memoria sul server, e come si scarica.
#   Ollama: GET /api/ps → per ogni modello «name», «size», «size_vram»,
#       «expires_at». Si scarica con POST /api/generate
#       {"model": nome, "keep_alive": 0} → «done_reason»: «unload».
#   llama-server a più modelli: GET /v1/models → per ogni modello
#       «status.value»: loaded, loading, sleeping, unloaded. Solo «loaded» e
#       «loading» occupano la scheda. Si scarica con POST /models/unload
#       {"model": nome} → {"success": true}. Quanta memoria occupa non lo dice.
#   Un altro server compatibile con OpenAI, senza «status»: non si sa.
# «status» porta anche «args» e «preset», con i percorsi dei file sulla
# macchina: da qui escono solo il nome e lo stato, il resto non si tiene.
LOADED_TIMEOUT_S = 5
UNLOAD_TIMEOUT_S = 15
_IN_MEMORY_STATES = ("loaded", "loading")


def _loaded_from_ollama(data: Any) -> Optional[List[Dict[str, Any]]]:
    """Da /api/ps: i modelli in memoria, o None se la risposta non è quella."""
    if not isinstance(data, dict) or not isinstance(data.get("models"), list):
        return None
    loaded = []
    for item in data["models"]:
        if not isinstance(item, dict):
            continue
        name = item.get("name") or item.get("model")
        if not isinstance(name, str) or not name:
            continue
        size = item.get("size")
        size_vram = item.get("size_vram")
        expires_at = item.get("expires_at")
        loaded.append({
            "name": name,
            "state": "loaded",
            "size": size if isinstance(size, int) and not isinstance(size, bool) else None,
            "size_vram": (size_vram if isinstance(size_vram, int)
                          and not isinstance(size_vram, bool) else None),
            "expires_at": expires_at if isinstance(expires_at, str) else None,
        })
    return loaded


def _loaded_from_openai(data: Any) -> Optional[List[Dict[str, Any]]]:
    """Da /v1/models: i modelli «loaded» o «loading». None se nessuna voce
    porta «status.value» (il server non lo dice) o la risposta non si legge."""
    items = data.get("data") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return None
    says = False
    loaded = []
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get("id"), str):
            continue
        status = item.get("status")
        value = status.get("value") if isinstance(status, dict) else None
        if not isinstance(value, str):
            continue
        says = True
        if value in _IN_MEMORY_STATES:
            # solo nome e stato: «args» e «preset» restano fuori
            loaded.append({"name": item["id"], "state": value,
                           "size": None, "size_vram": None, "expires_at": None})
    return loaded if says else None


def fetch_loaded_models(
    base_url: str,
    api_key: str = "",
    kind: str = "",
    timeout: float = LOADED_TIMEOUT_S,
    session: Any = None,
) -> Dict[str, Any]:
    """
    Chiede a un server quali modelli ha in memoria (v1.22.0).

    Args:
        base_url: l'indirizzo del server, con o senza «/v1»
        api_key: la chiave del server, se ne ha una
        kind: "ollama" | "openai" se si sa già (lo dice l'elenco dei
            modelli); vuoto: si prova /api/ps e poi /v1/models
        timeout: secondi d'attesa per ogni chiamata
        session: chi fa le richieste (nei test, una finta)

    Returns:
        {"known": bool, "kind": "ollama" | "openai" | "", "models": [...],
         "error": "..."}
        - «known» vero: «models» è l'elenco dei modelli in memoria (anche
          vuoto: nessuno). Ogni voce: «name», «state» (loaded | loading),
          «size», «size_vram», «expires_at» (None quando il server non lo dà).
        - «known» falso ed «error» vuoto: il server risponde ma non lo dice.
        - «error» non vuoto: una riga per l'utente (spento, chiave, blocco).
        Non solleva eccezioni.
    """
    http = session or requests
    root = _server_root(base_url)
    where = _host_label(root)
    kwargs: Dict[str, Any] = {"timeout": timeout}
    if api_key:
        kwargs["headers"] = {"Authorization": f"Bearer {api_key}"}

    def result(known: bool, found_kind: str = "", models: Any = None,
               error: str = "") -> Dict[str, Any]:
        return {"known": known, "kind": found_kind, "models": models or [], "error": error}

    steps = [
        ("ollama", root + "/api/ps", _loaded_from_ollama),
        ("openai", root + "/v1/models", _loaded_from_openai),
    ]
    if kind in ("ollama", "openai"):
        steps = [s for s in steps if s[0] == kind]

    codes = []
    answered_kind = ""
    for step_kind, url, read in steps:
        blocked, reason = is_blocked(url)
        if blocked:
            print(f"⚠️ Richiesta non eseguita verso {url}: {reason}")
            return result(False, error=f"indirizzo bloccato per sicurezza ({reason})")
        try:
            response = http.get(url, **kwargs)
        except requests.Timeout:
            return result(False, error=f"{where} non ha risposto entro {timeout:g} secondi")
        except requests.RequestException:
            return result(False, error=f"{where} non risponde (server spento o indirizzo sbagliato)")
        codes.append(response.status_code)
        if response.status_code != 200:
            continue
        try:
            data = response.json()
        except Exception:
            continue
        loaded = read(data)
        if loaded is not None:
            return result(True, step_kind, loaded)
        if step_kind == "openai" and isinstance(data, dict) and isinstance(data.get("data"), list):
            # l'elenco c'è, ma senza «status»: il server non lo dice
            answered_kind = "openai"

    refused = next((c for c in codes if c in (401, 403)), None)
    if refused:
        if api_key:
            return result(False, error=f"{where} ha rifiutato la chiave ({refused})")
        return result(False, error=f"{where} chiede una chiave ({refused}): scrivila in «API Key»")
    return result(False, answered_kind)


def unload_model(
    base_url: str,
    model: str,
    kind: str,
    api_key: str = "",
    timeout: float = UNLOAD_TIMEOUT_S,
    session: Any = None,
) -> Dict[str, Any]:
    """
    Scarica un modello dalla memoria del server (v1.22.0). Solo questo:
    non carica, non cancella file. Il modello si ricarica da solo alla
    domanda dopo.

    Args:
        kind: "ollama" (POST /api/generate, keep_alive 0) oppure "openai"
            (llama-server: POST /models/unload); lo dice fetch_loaded_models

    Returns:
        {"ok": bool, "error": "..."}: «error» è una riga per l'utente.
        Non solleva eccezioni.
    """
    root = _server_root(base_url)
    where = _host_label(root)

    def fail(reason: str) -> Dict[str, Any]:
        return {"ok": False, "error": reason}

    if not model:
        return fail("manca il nome del modello")
    if kind == "ollama":
        url, body = root + "/api/generate", {"model": model, "keep_alive": 0}
    elif kind == "openai":
        url, body = root + "/models/unload", {"model": model}
    else:
        return fail("non si sa che tipo di server è: premi «🔄 Aggiorna stato» e riprova")

    blocked, reason = is_blocked(url)
    if blocked:
        print(f"⚠️ Richiesta non eseguita verso {url}: {reason}")
        return fail(f"indirizzo bloccato per sicurezza ({reason})")
    kwargs: Dict[str, Any] = {"json": body, "timeout": timeout}
    if api_key:
        kwargs["headers"] = {"Authorization": f"Bearer {api_key}"}
    try:
        response = (session or requests).post(url, **kwargs)
    except requests.Timeout:
        return fail(f"{where} non ha risposto entro {timeout:g} secondi")
    except requests.RequestException:
        return fail(f"{where} non risponde (server spento o indirizzo sbagliato)")

    code = response.status_code
    if code in (401, 403):
        if api_key:
            return fail(f"{where} ha rifiutato la chiave ({code})")
        return fail(f"{where} chiede una chiave ({code}): scrivila in «API Key»")
    if code in (404, 405, 501):
        if kind == "ollama":
            return fail(f"{where} non conosce il modello o il comando ({code})")
        return fail(f"{where} non conosce il comando per scaricare un modello ({code})")
    if code != 200:
        return fail(f"{where} ha risposto {code}")
    try:
        data = response.json()
    except Exception:
        data = None
    if kind == "openai" and isinstance(data, dict) and data.get("success") is False:
        return fail(f"{where} ha risposto che lo sgancio non è riuscito")
    return {"ok": True, "error": ""}


def get_remote_models(base_url: str, api_key: str = "") -> List[str]:
    """
    I nomi dei modelli di un Remote host: Ollama (/api/tags) o un server
    compatibile con OpenAI (/v1/models). Lista vuota se l'elenco non arriva.
    """
    return fetch_remote_models(base_url, api_key)["models"]


def get_remote_ollama_models(base_url: str) -> List[str]:
    """Il nome di prima della 1.20.0: vale get_remote_models."""
    return get_remote_models(base_url)


# 🧠 v1.16.2 — il ragionamento del modello (solo in casa: Local e Remote host).
# L'Ollama della DGX accetta solo `reasoning_effort` su /v1/chat/completions
# (misure dell'Hub, 10/11/2026); con "none" nessun errore anche sui modelli
# che non ragionano. Ai fornitori cloud e a «Custom» non si manda niente in più.
REASONING_LEVELS = {
    "Spento": "none",
    "Basso": "low",
    "Medio": "medium",
    "Alto": "high",
}
DEFAULT_REASONING_LEVEL = "Spento"

EMPTY_ANSWER_MESSAGE = (
    "il modello ha ragionato senza arrivare a una risposta: riprova con il "
    "ragionamento spento o una domanda più semplice"
)


class EmptyModelAnswer(Exception):
    """Il modello ha risposto, ma senza testo (v1.16.2).

    Caso tipico: Qwen con il ragionamento acceso arriva al limite dei token
    mentre ragiona, e la risposta resta vuota."""

    def __init__(self, message: str = EMPTY_ANSWER_MESSAGE):
        super().__init__(message)


def reasoning_effort_for(connection_type: str, level: Optional[str]) -> Optional[str]:
    """Il valore di `reasoning_effort` da mandare, o None se non va mandato.

    Solo per Local (Ollama) e Remote host; per il cloud (OpenAI, Anthropic,
    Gemini, Custom) sempre None. Un livello sconosciuto vale «Spento»."""
    if connection_type == "Cloud provider":
        return None
    return REASONING_LEVELS.get(level or DEFAULT_REASONING_LEVEL, REASONING_LEVELS[DEFAULT_REASONING_LEVEL])


class ReasoningOpenAILikeClient(OpenAILikeClient):
    """OpenAILikeClient che aggiunge `reasoning_effort` a ogni chiamata (v1.16.2).

    Il client di Datapizza inoltra i **kwargs di invoke / stream_invoke fino a
    chat.completions.create; qui si mette il valore scelto, a meno che chi
    chiama non ne passi già uno."""

    def __init__(self, *args: Any, reasoning_effort: str, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self.reasoning_effort = reasoning_effort

    def _with_effort(self, kwargs: dict) -> dict:
        kwargs.setdefault("reasoning_effort", self.reasoning_effort)
        return kwargs

    def invoke(self, *args: Any, **kwargs: Any) -> Any:
        return super().invoke(*args, **self._with_effort(kwargs))

    def stream_invoke(self, *args: Any, **kwargs: Any) -> Any:
        return super().stream_invoke(*args, **self._with_effort(kwargs))

    async def a_invoke(self, *args: Any, **kwargs: Any) -> Any:
        return await super().a_invoke(*args, **self._with_effort(kwargs))

    def a_stream_invoke(self, *args: Any, **kwargs: Any) -> Any:
        return super().a_stream_invoke(*args, **self._with_effort(kwargs))


def create_client(
    connection_type: str,
    provider: str,
    api_key: str,
    model: str,
    system_prompt: str,
    base_url: str,
    temperature: float,
    hybrid: Any = None,
    on_anonymized: Any = None,
    pii_memory: Any = None,
    hybrid_error: Any = None,
    reasoning_effort: Optional[str] = None,
) -> Any:
    """
    Il punto unico verso i modelli (SPEC §3).

    Senza `hybrid`, o con `hybrid.pii.enabled` falso, o con la destinazione
    in casa: il client di sempre (_create_raw_client), identico alla 1.15.4.
    Con rizzo-pii acceso e la destinazione fuori casa (core.egress):
    GuardedClient, che anonimizza prima dell'invio e ripristina in locale.
    Con il gateway di Annona acceso, rizzo-pii spento e la destinazione fuori
    casa: GatewayBlockedClient, che non manda niente (le chiamate laterali
    non passano da Annona e andrebbero al cloud in chiaro).

    Args:
        hybrid: HybridSettings (config.hybrid_settings), opzionale
        on_anonymized: callback(n_dati_tolti), opzionale
        pii_memory: PIISessionMemory della sessione (giro 7b), opzionale
        hybrid_error: il messaggio d'errore se la sezione hybrid: non si legge
            (v1.16.1). Con la destinazione fuori casa: HybridConfigBlockedClient,
            che non manda niente; in casa il client di sempre.
        reasoning_effort: "none" | "low" | "medium" | "high" (v1.16.2), opzionale;
            vale solo per Local (Ollama) e Remote host, anche dietro GuardedClient.
            Per il cloud si ignora: nessun parametro in più.
    """
    if hybrid_error:
        from core.egress import classify_destination

        if classify_destination(connection_type, provider, base_url)["outside"]:
            from core.pii_guard import HybridConfigBlockedClient

            return HybridConfigBlockedClient(str(hybrid_error))

    if hybrid is not None:
        from core.egress import classify_destination

        pii_on = bool(getattr(hybrid.pii, "enabled", False))
        annona = getattr(hybrid, "annona", None)
        gateway_on = bool(annona is not None and getattr(annona, "enabled", False)
                          and getattr(annona, "mode", "read") == "gateway")
        if (pii_on or gateway_on) and classify_destination(
                connection_type, provider, base_url)["outside"]:
            if not pii_on:
                # giro 5b — col gateway acceso, le chiamate che non passano da
                # Annona non vanno al cloud in chiaro: senza rizzo-pii si bloccano
                from core.pii_guard import GatewayBlockedClient

                return GatewayBlockedClient()

            from core.pii_client import PIIClient
            from core.pii_guard import GuardedClient

            def factory(clean_system_prompt: str) -> Any:
                return _create_raw_client(
                    connection_type, provider, api_key, model,
                    clean_system_prompt, base_url, temperature,
                    reasoning_effort=reasoning_effort,
                )

            return GuardedClient(
                client_factory=factory,
                system_prompt=system_prompt,
                pii=PIIClient(hybrid.pii.url, timeout=hybrid.pii.timeout_s),
                exclude_tags=hybrid.pii.exclude_tags,
                on_anonymized=on_anonymized,
                memory=pii_memory,
            )

    return _create_raw_client(
        connection_type, provider, api_key, model, system_prompt, base_url, temperature,
        reasoning_effort=reasoning_effort,
    )


def _create_raw_client(
    connection_type: str,
    provider: str,
    api_key: str,
    model: str,
    system_prompt: str,
    base_url: str,
    temperature: float,
    reasoning_effort: Optional[str] = None,
) -> Any:
    """
    Crea client LLM in base alla configurazione.
    
    Supporta:
    - Cloud provider (OpenAI, Anthropic, Google)
    - Remote host (OpenAI-like API)
    - Local Ollama
    
    Args:
        connection_type: "Cloud provider" | "Remote host" | "Local (Ollama)"
        provider: Nome provider cloud (se applicabile)
        api_key: API key
        model: Nome modello
        system_prompt: System prompt
        base_url: URL base per API
        temperature: Temperatura generazione
        
    Returns:
        Client LLM configurato
    """
    if connection_type == "Cloud provider":
        if provider == "OpenAI":
            return ClientFactory.create(
                provider=Provider.OPENAI, 
                api_key=api_key, 
                model=model, 
                temperature=temperature, 
                system_prompt=system_prompt
            )
        elif provider == "Anthropic (Claude)":
            return ClientFactory.create(
                provider=Provider.ANTHROPIC, 
                api_key=api_key, 
                model=model, 
                temperature=temperature, 
                system_prompt=system_prompt
            )
        elif provider == "Google Gemini":
            return ClientFactory.create(
                provider=Provider.GOOGLE, 
                api_key=api_key, 
                model=model, 
                temperature=temperature, 
                system_prompt=system_prompt
            )
        else:
            # Custom provider
            # H1c: blocco SSRF — base_url arbitrario verso endpoint metadati cloud
            blocked, reason = is_blocked(base_url)
            if blocked:
                raise BlockedURLError(f"🔒 Connessione bloccata per sicurezza: {reason}")
            return OpenAILikeClient(
                api_key=api_key, 
                model=model, 
                system_prompt=system_prompt, 
                base_url=base_url, 
                temperature=temperature
            )
    else:
        # Local (Ollama) o Remote host
        # H1c: blocco SSRF — base_url arbitrario verso endpoint metadati cloud
        blocked, reason = is_blocked(base_url)
        if blocked:
            raise BlockedURLError(f"🔒 Connessione bloccata per sicurezza: {reason}")
        if reasoning_effort:
            # 🧠 v1.16.2 — in casa: reasoning_effort in ogni chiamata
            return ReasoningOpenAILikeClient(
                api_key=api_key or "ollama",
                model=model,
                system_prompt=system_prompt,
                base_url=base_url,
                temperature=temperature,
                reasoning_effort=reasoning_effort,
            )
        return OpenAILikeClient(
            api_key=api_key or "ollama",
            model=model, 
            system_prompt=system_prompt, 
            base_url=base_url, 
            temperature=temperature
        )


# ADR-0001 — Vision local-only.
# L'adapter openai_like ricostruisce il data URI come data:image/{extension};base64,...
# quindi "extension" deve essere il sottotipo MIME (jpeg, non jpg).
_MIME_TO_EXTENSION = {
    "image/png": "png",
    "image/jpeg": "jpeg",
    "image/gif": "gif",
    "image/webp": "webp",
}


def build_media_blocks(images_data: List[dict]) -> List[MediaBlock]:
    """
    Converte le immagini preparate da enrich_prompt_with_files in MediaBlock
    Datapizza da passare a stream_invoke (ADR-0001).

    Args:
        images_data: Lista di dict con chiavi "base64" e "mime_type"

    Returns:
        Lista di MediaBlock (uno per immagine)
    """
    blocks = []
    for img in images_data:
        mime = img.get("mime_type", "")
        blocks.append(MediaBlock(media=Media(
            extension=_MIME_TO_EXTENSION.get(mime, mime.split("/")[-1] or "png"),
            media_type="image",
            source_type="base64",
            source=img["base64"],
        )))
    return blocks
