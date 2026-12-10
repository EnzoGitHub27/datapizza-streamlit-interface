# tests/test_loaded_models.py
# DeepAiUG v1.22.0 (giro 20) — quattro cose:
#   A. che cosa c'è in memoria sul server: /api/ps per Ollama, «status.value»
#      di /v1/models per un llama-server a più modelli; un server che non lo
#      dice è «non si sa», non «nessuno». Lo stato si chiede solo con un
#      pulsante, e il riquadro sta sotto il menu «Modello»;
#   B. «Scarica dalla memoria»: keep_alive 0 per Ollama, /models/unload per
#      il llama-server;
#   C. l'altra voce della stessa macchina (stesso host in remote_servers.yaml);
#   D. le immagini da «capabilities» di /api/tags, l'elenco di «Local» via
#      HTTP con «ollama list» come ripiego, la riga «🖼️ legge le immagini».
# Server FINTO (tests/fakes_http.py), nessuna rete.
# ============================================================================

import json
from datetime import datetime, timedelta, timezone

import pytest
import requests
from streamlit.testing.v1 import AppTest

import core
import core.llm_client as llm
from core.llm_client import (
    fetch_loaded_models,
    fetch_local_models,
    fetch_remote_models,
    unload_model,
)
from tests.fakes_http import FakeResponse, FakeSession, connection_refused
from ui.file_upload import VISION_MARK
from ui.sidebar.loaded_models import (
    NEVER_ASKED,
    NOTHING_LOADED,
    SERVER_DOES_NOT_SAY,
    UNLOAD_LABEL,
    UNLOAD_WARNING,
    expiry_text,
    memory_text,
    model_line,
    same_model,
    sibling_line,
    sibling_servers,
)

OLLAMA = "http://192.168.1.21:11434/v1"
LLAMA_SERVER = "http://192.168.1.21:8080/v1"
DGX_OLLAMA = "http://192.168.1.227:11434/v1"
DOPEY = "http://192.168.1.151:11434/v1"
LOCAL = "http://localhost:11434/v1"
METADATA = "http://169.254.169.254/v1"

NEMOTRON = "unsloth/NVIDIA-Nemotron-3.5-Bolt-E4B-GGUF:BF16"
QWEN = "unsloth/Qwen4-35B-A3B-GGUF:Q4_K_M"
INKLING = "unsloth/Inkling-2-Mini-GGUF:Q4_K_XL"
GEMMA = "unsloth/gemma-4-12b-it-GGUF:Q8_K_XL"

# La forma vera di /api/ps (Precision, Ollama 0.40.21, 10/12/2026)
PS_LLAMA32 = {
    "name": "llama3.2:latest", "model": "llama3.2:latest", "size": 5987767418,
    "digest": "a80c4f17acd5", "details": {"family": "llama"},
    "expires_at": "2026-12-10T13:02:59.071812846+01:00",
    "size_vram": 5987767418, "context_length": 32768,
}
PS_GPT_OSS = {
    "name": "gpt-oss:20b", "model": "gpt-oss:20b", "size": 14000000000,
    "expires_at": "2026-12-10T13:10:00+01:00", "size_vram": 9000000000,
}

SEGRETO = "/home/kimi/.unsloth/llama.cpp/build/bin/llama-server"


def _v1_model(name, value=None):
    """Una voce di /v1/models del llama-server, con «args» e «preset» come quelli veri."""
    item = {"id": name, "object": "model", "owned_by": "llamacpp",
            "architecture": {"input_modalities": ["text", "image"]}}
    if value is not None:
        item["status"] = {
            "value": value,
            "args": [SEGRETO, "--host", "127.0.0.1", "--port", "57971", "--hf-repo", name],
            "preset": f"[{name}]\nctx-size = 32768\nhf-repo = {name}\n",
        }
    return item


def _v1(**values):
    return {"object": "list", "data": [_v1_model(n, v) for n, v in values.items()]}


V1_FOUR_STATES = {"object": "list", "data": [
    _v1_model(NEMOTRON, "loaded"), _v1_model(GEMMA, "loading"),
    _v1_model(QWEN, "sleeping"), _v1_model(INKLING, "unloaded"),
]}
V1_NOTHING = {"object": "list", "data": [
    _v1_model(NEMOTRON, "unloaded"), _v1_model(QWEN, "sleeping")]}
V1_NO_STATUS = {"object": "list", "data": [_v1_model("modello-a"), _v1_model("modello-b")]}


def _paths(session):
    return [(c["method"], c["path"]) for c in session.calls]


def _ps(*models):
    return FakeSession({("get", "/api/ps"): FakeResponse(200, {"models": list(models)})})


# === A. il core: Ollama ==============================================================

def test_ollama_with_one_model_in_memory():
    s = _ps(PS_LLAMA32)
    got = fetch_loaded_models(OLLAMA, kind="ollama", session=s)
    assert got == {"known": True, "kind": "ollama", "error": "", "models": [{
        "name": "llama3.2:latest", "state": "loaded", "size": 5987767418,
        "size_vram": 5987767418, "expires_at": "2026-12-10T13:02:59.071812846+01:00"}]}
    assert _paths(s) == [("get", "/api/ps")]
    assert s.calls[0]["timeout"] == 5 and "headers" not in s.calls[0]


def test_ollama_with_two_models_in_memory():
    got = fetch_loaded_models(OLLAMA, kind="ollama", session=_ps(PS_LLAMA32, PS_GPT_OSS))
    assert [m["name"] for m in got["models"]] == ["llama3.2:latest", "gpt-oss:20b"]
    assert got["models"][1]["size_vram"] == 9000000000 and got["models"][1]["size"] == 14000000000


def test_ollama_with_no_model_is_known_and_empty():
    got = fetch_loaded_models(OLLAMA, kind="ollama", session=_ps())
    assert got == {"known": True, "kind": "ollama", "models": [], "error": ""}


def test_ollama_fields_that_are_missing_stay_unknown():
    got = fetch_loaded_models(OLLAMA, kind="ollama", session=_ps({"name": "vecchio:latest"}))
    assert got["models"] == [{"name": "vecchio:latest", "state": "loaded", "size": None,
                              "size_vram": None, "expires_at": None}]


# === A. il core: llama-server ========================================================

def test_llama_server_loaded_and_loading_are_in_memory_sleeping_and_unloaded_are_not():
    s = FakeSession({("get", "/v1/models"): FakeResponse(200, V1_FOUR_STATES)})
    got = fetch_loaded_models(LLAMA_SERVER, kind="openai", session=s)
    assert got["known"] and got["kind"] == "openai" and got["error"] == ""
    assert [(m["name"], m["state"]) for m in got["models"]] == [
        (NEMOTRON, "loaded"), (GEMMA, "loading")]
    assert _paths(s) == [("get", "/v1/models")]


def test_llama_server_does_not_say_how_much_memory():
    s = FakeSession({("get", "/v1/models"): FakeResponse(200, V1_FOUR_STATES)})
    for m in fetch_loaded_models(LLAMA_SERVER, kind="openai", session=s)["models"]:
        assert m["size"] is None and m["size_vram"] is None and m["expires_at"] is None
        assert memory_text(m) == "" and expiry_text(m["expires_at"]) == ""


def test_llama_server_with_nothing_loaded_is_known_and_empty():
    s = FakeSession({("get", "/v1/models"): FakeResponse(200, V1_NOTHING)})
    assert fetch_loaded_models(LLAMA_SERVER, kind="openai", session=s) == {
        "known": True, "kind": "openai", "models": [], "error": ""}


def test_server_without_status_is_unknown_not_empty():
    s = FakeSession({("get", "/v1/models"): FakeResponse(200, V1_NO_STATUS)})
    got = fetch_loaded_models(LLAMA_SERVER, kind="openai", session=s)
    assert got == {"known": False, "kind": "openai", "models": [], "error": ""}


def test_args_and_preset_never_leave_the_function():
    s = FakeSession({("get", "/v1/models"): FakeResponse(200, V1_FOUR_STATES)})
    got = json.dumps(fetch_loaded_models(LLAMA_SERVER, kind="openai", session=s))
    assert SEGRETO not in got and "preset" not in got and "args" not in got
    assert "ctx-size" not in got and "57971" not in got


def test_args_and_preset_are_not_printed(capsys):
    s = FakeSession({("get", "/v1/models"): FakeResponse(200, V1_FOUR_STATES)})
    fetch_loaded_models(LLAMA_SERVER, session=s)
    printed = "".join(capsys.readouterr())
    assert SEGRETO not in printed and "preset" not in printed


# === A. il core: il tipo di server non si sa =========================================

def test_unknown_kind_tries_ollama_first_and_stops_there():
    s = _ps(PS_LLAMA32)
    got = fetch_loaded_models(OLLAMA, session=s)
    assert got["kind"] == "ollama" and len(got["models"]) == 1
    assert _paths(s) == [("get", "/api/ps")]


def test_unknown_kind_goes_on_to_v1_models_like_the_list_does():
    s = FakeSession({("get", "/v1/models"): FakeResponse(200, V1_FOUR_STATES)})  # /api/ps: 404
    got = fetch_loaded_models(LLAMA_SERVER, session=s)
    assert got["known"] and got["kind"] == "openai" and len(got["models"]) == 2
    assert _paths(s) == [("get", "/api/ps"), ("get", "/v1/models")]


def test_known_kind_asks_only_its_own_address():
    s = FakeSession({("get", "/api/ps"): FakeResponse(200, {"models": [PS_LLAMA32]}),
                     ("get", "/v1/models"): FakeResponse(200, V1_NO_STATUS)})
    assert fetch_loaded_models(LLAMA_SERVER, kind="openai", session=s)["known"] is False
    assert _paths(s) == [("get", "/v1/models")]


def test_a_server_that_is_neither_is_unknown():
    got = fetch_loaded_models(OLLAMA, session=FakeSession())
    assert got == {"known": False, "kind": "", "models": [], "error": ""}


@pytest.mark.parametrize("body", [{"altro": 1}, {"models": "no"}, ["lista"], None])
def test_api_ps_that_is_not_the_list_is_unknown(body):
    s = FakeSession({("get", "/api/ps"): FakeResponse(200, body)})
    got = fetch_loaded_models(OLLAMA, kind="ollama", session=s)
    assert got["known"] is False and got["error"] == ""


@pytest.mark.parametrize("base_url", ["http://192.168.1.21:11434/v1", "http://192.168.1.21:11434",
                                      "http://192.168.1.21:11434/v1/"])
def test_status_address_with_or_without_v1(base_url):
    s = _ps()
    assert fetch_loaded_models(base_url, kind="ollama", session=s)["known"]
    assert _paths(s) == [("get", "/api/ps")]


# === A. il core: errori, chiave, blocco ==============================================

def test_server_off_is_one_line_and_one_call():
    s = FakeSession({("get", "/api/ps"): connection_refused()})
    got = fetch_loaded_models(OLLAMA, session=s)
    assert got["known"] is False and got["models"] == []
    assert got["error"] == "192.168.1.21:11434 non risponde (server spento o indirizzo sbagliato)"
    assert len(s.calls) == 1


def test_timeout_says_the_seconds():
    s = FakeSession({("get", "/api/ps"): requests.Timeout("lento")})
    got = fetch_loaded_models(OLLAMA, timeout=3, session=s)
    assert got["error"] == "192.168.1.21:11434 non ha risposto entro 3 secondi"
    assert s.calls[0]["timeout"] == 3


def test_key_goes_with_the_status_request():
    s = _ps()
    fetch_loaded_models(OLLAMA, "segreta", kind="ollama", session=s)
    assert s.calls[0]["headers"] == {"Authorization": "Bearer segreta"}


@pytest.mark.parametrize("key, wanted", [
    ("sbagliata", "ha rifiutato la chiave (401)"),
    ("", "chiede una chiave (401): scrivila in «API Key»"),
])
def test_refused_key_is_said(key, wanted):
    s = FakeSession({("get", "/api/ps"): FakeResponse(401, {}),
                     ("get", "/v1/models"): FakeResponse(401, {})})
    got = fetch_loaded_models(OLLAMA, key, session=s)
    assert got["known"] is False and wanted in got["error"]


def test_blocked_address_makes_no_status_request():
    s = FakeSession()
    got = fetch_loaded_models(METADATA, session=s)
    assert s.calls == [] and got["known"] is False
    assert "indirizzo bloccato per sicurezza" in got["error"]


# === B. il core: lo sgancio ==========================================================

def test_ollama_unload_is_generate_with_keep_alive_zero():
    s = FakeSession({("post", "/api/generate"): FakeResponse(
        200, {"model": "llama3.2", "response": "", "done": True, "done_reason": "unload"})})
    assert unload_model(OLLAMA, "llama3.2:latest", "ollama", session=s) == {"ok": True, "error": ""}
    assert _paths(s) == [("post", "/api/generate")]
    assert s.calls[0]["json"] == {"model": "llama3.2:latest", "keep_alive": 0}
    assert s.calls[0]["timeout"] == 15 and "headers" not in s.calls[0]


def test_llama_server_unload_is_models_unload():
    s = FakeSession({("post", "/models/unload"): FakeResponse(200, {"success": True})})
    assert unload_model(LLAMA_SERVER, NEMOTRON, "openai", session=s) == {"ok": True, "error": ""}
    assert _paths(s) == [("post", "/models/unload")]  # alla radice, non sotto /v1
    assert s.calls[0]["json"] == {"model": NEMOTRON}


@pytest.mark.parametrize("kind, path", [("ollama", "/api/generate"), ("openai", "/models/unload")])
def test_key_goes_with_the_unload(kind, path):
    s = FakeSession({("post", path): FakeResponse(200, {"success": True})})
    unload_model(OLLAMA, "modello", kind, "segreta", session=s)
    assert s.calls[0]["headers"] == {"Authorization": "Bearer segreta"}


@pytest.mark.parametrize("kind, path", [("ollama", "/api/generate"), ("openai", "/models/unload")])
def test_unload_with_the_server_off(kind, path):
    s = FakeSession({("post", path): connection_refused()})
    got = unload_model(OLLAMA, "modello", kind, session=s)
    assert got == {"ok": False,
                   "error": "192.168.1.21:11434 non risponde (server spento o indirizzo sbagliato)"}


@pytest.mark.parametrize("kind, path", [("ollama", "/api/generate"), ("openai", "/models/unload")])
@pytest.mark.parametrize("key, wanted", [("sbagliata", "ha rifiutato la chiave (403)"),
                                         ("", "chiede una chiave (403)")])
def test_unload_with_the_key_refused(kind, path, key, wanted):
    s = FakeSession({("post", path): FakeResponse(403, {})})
    got = unload_model(OLLAMA, "modello", kind, key, session=s)
    assert not got["ok"] and wanted in got["error"]


def test_llama_server_that_does_not_know_the_command():
    got = unload_model(LLAMA_SERVER, NEMOTRON, "openai", session=FakeSession())  # 404
    assert got == {"ok": False, "error": "192.168.1.21:8080 non conosce il comando per "
                                         "scaricare un modello (404)"}


def test_ollama_that_does_not_know_the_model():
    got = unload_model(OLLAMA, "non-esiste", "ollama", session=FakeSession())  # 404
    assert not got["ok"] and "non conosce il modello o il comando (404)" in got["error"]


def test_llama_server_that_says_no():
    s = FakeSession({("post", "/models/unload"): FakeResponse(200, {"success": False})})
    got = unload_model(LLAMA_SERVER, NEMOTRON, "openai", session=s)
    assert not got["ok"] and "non è riuscito" in got["error"]


def test_unload_other_error_code_and_timeout():
    s = FakeSession({("post", "/models/unload"): FakeResponse(500, {})})
    assert unload_model(LLAMA_SERVER, NEMOTRON, "openai", session=s)["error"].endswith("ha risposto 500")
    s = FakeSession({("post", "/api/generate"): requests.Timeout("lento")})
    assert "non ha risposto entro 15 secondi" in unload_model(OLLAMA, "m", "ollama", session=s)["error"]


@pytest.mark.parametrize("kind", ["", "altro"])
def test_unload_without_knowing_the_server_sends_nothing(kind):
    s = FakeSession()
    got = unload_model(OLLAMA, "modello", kind, session=s)
    assert s.calls == [] and not got["ok"]


def test_unload_without_a_name_or_to_a_blocked_address_sends_nothing():
    s = FakeSession()
    assert not unload_model(OLLAMA, "", "ollama", session=s)["ok"]
    got = unload_model(METADATA, "modello", "ollama", session=s)
    assert s.calls == [] and "indirizzo bloccato per sicurezza" in got["error"]


def test_the_only_commands_are_status_and_unload():
    """Solo scaricare dalla memoria: nel modulo non c'è nessun altro comando."""
    source = open(llm.__file__, encoding="utf-8").read()
    for forbidden in ("/models/load", "/api/delete", "/api/pull", "/api/create", "/api/copy"):
        assert forbidden + '"' not in source


# === A. le righe del riquadro ========================================================

NOW = datetime(2026, 12, 10, 12, 58, 0, tzinfo=timezone(timedelta(hours=1)))


def test_memory_text():
    assert memory_text({"size": 5987767418, "size_vram": 5987767418}) == "6,0 GB sulla scheda"
    assert memory_text({"size": 14000000000, "size_vram": 9000000000}) == \
        "14,0 GB, di cui 9,0 GB sulla scheda"
    assert memory_text({"size": 2000000000, "size_vram": 0}) == "2,0 GB in RAM, niente sulla scheda"
    assert memory_text({"size": None, "size_vram": None}) == ""


def test_expiry_text():
    assert expiry_text("2026-12-10T13:02:59.071812846+01:00", NOW) == \
        "si scarica da solo alle 13:02 (fra 4 min)"
    assert expiry_text("2026-12-10T12:02:59Z", NOW) == "si scarica da solo alle 13:02 (fra 4 min)"
    assert expiry_text("2026-12-10T12:58:30+01:00", NOW) == \
        "si scarica da solo alle 12:58 (fra meno di un minuto)"
    assert expiry_text("2026-12-10T15:03:00+01:00", NOW) == \
        "si scarica da solo alle 15:03 (fra 2 h 5 min)"
    assert expiry_text("2026-12-10T12:50:00+01:00", NOW) == "doveva scaricarsi alle 12:50"
    assert expiry_text("2318-03-21T00:00:00+01:00", NOW) == "non si scarica da solo"
    assert expiry_text(None, NOW) == "" and expiry_text("non è un'ora", NOW) == ""


def test_the_chosen_model_is_recognised():
    line = model_line({"name": "llama3.2:latest", "state": "loaded", "size": 5987767418,
                       "size_vram": 5987767418,
                       "expires_at": "2026-12-10T13:02:59.071812846+01:00"},
                      "llama3.2:latest", "ollama", NOW)
    assert line == ("🟢 `llama3.2:latest` · 6,0 GB sulla scheda · "
                    "si scarica da solo alle 13:02 (fra 4 min) · **il modello scelto**")
    other = model_line({"name": "gpt-oss:20b", "state": "loaded"}, "llama3.2:latest", "ollama", NOW)
    assert other == "⚪ `gpt-oss:20b`"
    loading = model_line({"name": GEMMA, "state": "loading"}, QWEN, "openai", NOW)
    assert loading == f"⚪ `{GEMMA}` · si sta caricando"


def test_same_model_knows_ollama_latest():
    assert same_model("llama3.2:latest", "llama3.2", "ollama")
    assert not same_model("llama3.2:latest", "llama3.2", "openai")
    assert not same_model("llama3.2:3b", "llama3.2", "ollama")
    assert same_model(QWEN, QWEN, "openai") and not same_model("", "", "ollama")


# === C. la voce sorella: chi è =======================================================

SERVERS = [
    {"id": "precision_ollama", "name": "Ollama · P6000", "icon": "🚀",
     "host": "192.168.1.21", "port": 11434},
    {"id": "precision_unsloth", "name": "Unsloth · P6000", "icon": "🦙",
     "host": "192.168.1.21", "port": 8080},
    {"id": "dgx_ollama", "name": "Ollama · DGX", "icon": "🧠",
     "host": "192.168.1.227", "port": 11434},
    {"id": "dopey", "name": "Ollama · Dopey", "icon": "🤖", "host": "192.168.1.151", "port": 11434},
]


def test_sibling_is_the_other_entry_on_the_same_host():
    assert sibling_servers(SERVERS, LLAMA_SERVER) == [{"label": "Ollama · P6000", "url": OLLAMA}]
    assert sibling_servers(SERVERS, OLLAMA) == [{"label": "Unsloth · P6000", "url": LLAMA_SERVER}]


def test_no_sibling_when_the_host_is_alone_or_the_address_is_not_in_the_file():
    assert sibling_servers(SERVERS, DOPEY) == []
    assert sibling_servers(SERVERS, DGX_OLLAMA) == []
    assert sibling_servers(SERVERS, "http://192.168.1.21:1234/v1") == []  # scritto a mano
    assert sibling_servers([], OLLAMA) == [] and sibling_servers(None, OLLAMA) == []


def test_same_host_same_port_twice_is_not_a_sibling():
    twice = SERVERS + [{"id": "copia", "name": "Copia", "host": "192.168.1.21", "port": 8080}]
    assert sibling_servers(twice, LLAMA_SERVER) == [{"label": "Ollama · P6000", "url": OLLAMA}]


def test_sibling_lines():
    def sib(state):
        return {"label": "Ollama · P6000", "url": OLLAMA, "state": state}

    loaded = {"known": True, "kind": "ollama", "error": "", "models": [
        {"name": "llama3.2:latest", "size": 5987767418, "size_vram": 5987767418}]}
    assert sibling_line(sib(loaded)) == \
        "⚠️ Sulla stessa macchina, «Ollama · P6000» ha in memoria `llama3.2:latest` (6,0 GB)"
    no_size = {"known": True, "kind": "openai", "error": "", "models": [{"name": NEMOTRON}]}
    assert sibling_line(sib(no_size)).endswith(f"ha in memoria `{NEMOTRON}`")
    assert sibling_line(sib({"known": True, "models": [], "error": ""})) == \
        "Sulla stessa macchina, «Ollama · P6000» non ha modelli in memoria."
    assert sibling_line(sib({"known": False, "models": [], "error": "x non risponde"})) == \
        "Sulla stessa macchina, «Ollama · P6000» non risponde."
    assert sibling_line(sib({"known": False, "models": [], "error": ""})) == \
        "Sulla stessa macchina, «Ollama · P6000» non dice che cosa ha in memoria."


# === La sidebar: un server finto per indirizzo =======================================

class Rete:
    """Una rete finta: per ogni indirizzo (host:porta) una FakeSession."""

    def __init__(self, **servers):
        self.servers = servers  # {"192.168.1.21:11434": FakeSession}
        self.loaded_calls = []
        self.unload_calls = []

    def _session(self, base_url):
        where = llm._host_label(llm._server_root(base_url))
        return self.servers.setdefault(where, FakeSession({
            ("get", "/api/ps"): connection_refused(),
            ("get", "/v1/models"): connection_refused(),
            ("post", "/api/generate"): connection_refused(),
            ("post", "/models/unload"): connection_refused(),
        }))

    def fetch_loaded(self, base_url, api_key="", kind="", timeout=5, session=None):
        self.loaded_calls.append({"base_url": base_url, "api_key": api_key,
                                  "kind": kind, "timeout": timeout})
        return fetch_loaded_models(base_url, api_key, kind=kind, timeout=timeout,
                                   session=self._session(base_url))

    def unload(self, base_url, model, kind, api_key="", timeout=15, session=None):
        self.unload_calls.append({"base_url": base_url, "model": model, "kind": kind,
                                  "api_key": api_key})
        return unload_model(base_url, model, kind, api_key, session=self._session(base_url))

    def asked(self):
        return [c["base_url"] for c in self.loaded_calls]


CONFIG = {
    "mode": "custom_allowed", "default_server": "precision_unsloth",
    "servers": {s["id"]: {k: v for k, v in s.items() if k != "id"} for s in SERVERS},
    "settings": {"connection_timeout": 10, "show_refresh_button": True},
}
OLLAMA_LIST = {"models": ["gpt-oss:20b", "llama3.2:latest"], "kind": "ollama", "error": "",
               "vision": {"gpt-oss:20b": False, "llama3.2:latest": False}}
UNSLOTH_LIST = {"models": [INKLING, NEMOTRON, QWEN, GEMMA], "kind": "openai", "error": "",
                "vision": {INKLING: True, NEMOTRON: True, QWEN: True, GEMMA: True}}
OFF_LIST = {"models": [], "kind": "", "vision": {},
            "error": "Elenco dei modelli non disponibile: spento. Scrivi il nome del modello a mano."}
LISTS = {OLLAMA: OLLAMA_LIST, LLAMA_SERVER: UNSLOTH_LIST, DGX_OLLAMA: OLLAMA_LIST,
         DOPEY: OLLAMA_LIST}


def _sidebar(monkeypatch, rete, lists=None, config=CONFIG, connection_type="Remote host",
             local=None):
    """La sidebar vera; l'elenco è finto, stato e sgancio passano dalla rete finta."""
    listed = []

    def fake_fetch(base_url, api_key="", timeout=10, session=None):
        listed.append(base_url)
        return (lists or LISTS)[base_url]

    monkeypatch.setattr(core, "fetch_remote_models", fake_fetch)
    monkeypatch.setattr("config.settings.load_remote_servers_config", lambda *a, **k: config)
    monkeypatch.setattr("ui.sidebar.loaded_models.fetch_loaded_models", rete.fetch_loaded)
    monkeypatch.setattr("ui.sidebar.loaded_models.unload_model", rete.unload)
    if local is not None:
        monkeypatch.setattr("ui.sidebar.llm_config.fetch_local_models", local)

    def script():
        import streamlit as st

        from ui.sidebar.llm_config import render_llm_config

        out = render_llm_config()
        st.session_state["_out"] = {"model": out[3], "base_url": out[4]}

    at = AppTest.from_function(script, default_timeout=30)
    at.session_state["connection_type"] = connection_type
    at.run()
    assert not at.exception, at.exception
    return at, listed


def _click(at, label, nth=0):
    [b for b in at.sidebar.button if b.label == label or b.label.endswith(label)][nth].click().run()
    assert not at.exception, at.exception


def _refresh_models(at):
    _click(at, "Aggiorna modelli")


def _refresh_status(at):
    _click(at, "Aggiorna stato")


def _texts(at):
    return [e.value for e in list(at.sidebar.caption) + list(at.sidebar.markdown)]


def _has(at, piece):
    return any(piece in t for t in _texts(at))


def _server(at, label):
    [w for w in at.sidebar.selectbox if w.label == "Server"][0].set_value(label).run()
    assert not at.exception, at.exception


def _model(at, name):
    [w for w in at.sidebar.selectbox if w.label == "Modello"][0].set_value(name).run()
    assert not at.exception, at.exception


def _unload_buttons(at):
    return [b for b in at.sidebar.button if b.label.startswith(UNLOAD_LABEL)]


def _unsloth(models):
    return FakeSession({("get", "/v1/models"): FakeResponse(200, models),
                        ("post", "/models/unload"): FakeResponse(200, {"success": True})})


def _ollama(*models):
    return FakeSession({("get", "/api/ps"): FakeResponse(200, {"models": list(models)}),
                        ("post", "/api/generate"): FakeResponse(
                            200, {"done": True, "done_reason": "unload"})})


# === A. la sidebar: quando si chiede =================================================

def test_drawing_the_page_asks_nothing(monkeypatch):
    rete = Rete()
    at, listed = _sidebar(monkeypatch, rete)
    assert at.session_state["_out"]["base_url"] == LLAMA_SERVER
    assert _has(at, "In memoria sul server") and _has(at, NEVER_ASKED)
    for _ in range(3):
        at.run()
    _server(at, "🚀 Ollama · P6000")
    _server(at, "🦙 Unsloth · P6000")
    assert rete.loaded_calls == [] and rete.unload_calls == [] and listed == []
    assert "loaded_by_url" not in at.session_state or not at.session_state["loaded_by_url"]


def test_refresh_models_asks_the_status_once_and_redraws_ask_no_more(monkeypatch):
    rete = Rete(**{"192.168.1.21:8080": _unsloth(V1_NOTHING), "192.168.1.21:11434": _ollama()})
    at, _ = _sidebar(monkeypatch, rete)
    _refresh_models(at)
    assert rete.asked() == [LLAMA_SERVER, OLLAMA]  # il server scelto e la voce sorella
    assert rete.loaded_calls[0]["kind"] == "openai"  # il tipo lo sa già l'elenco
    assert _has(at, NOTHING_LOADED) and not _has(at, NEVER_ASKED)
    assert _has(at, "non è in diretta") and _has(at, "Stato delle ")
    at.run()
    _model(at, QWEN)
    assert rete.asked() == [LLAMA_SERVER, OLLAMA]  # nessuna richiesta in più


def test_the_box_has_its_own_button(monkeypatch):
    rete = Rete(**{"192.168.1.151:11434": _ollama(PS_LLAMA32)})
    at, listed = _sidebar(monkeypatch, rete)
    _server(at, "🤖 Ollama · Dopey")
    _refresh_status(at)
    assert listed == []  # l'elenco dei modelli non è stato chiesto
    assert rete.asked() == [DOPEY] and rete.loaded_calls[0]["kind"] == ""
    assert _has(at, "`llama3.2:latest`") and _has(at, "6,0 GB sulla scheda")
    _refresh_status(at)
    assert rete.asked() == [DOPEY, DOPEY] and rete.loaded_calls[1]["kind"] == "ollama"


def test_ollama_box_says_gigabytes_expiry_and_the_chosen_model(monkeypatch):
    soon = (datetime.now().astimezone() + timedelta(minutes=4, seconds=30)).isoformat()
    rete = Rete(**{"192.168.1.151:11434": _ollama({**PS_LLAMA32, "expires_at": soon}, PS_GPT_OSS)})
    at, _ = _sidebar(monkeypatch, rete)
    _server(at, "🤖 Ollama · Dopey")
    _refresh_models(at)
    lines = [t for t in _texts(at) if "`llama3.2:latest`" in t or "`gpt-oss:20b`" in t]
    assert at.session_state["_out"]["model"] == "gpt-oss:20b"
    assert "6,0 GB sulla scheda" in lines[0] and "(fra 4 min)" in lines[0]
    assert lines[0].startswith("⚪") and "il modello scelto" not in lines[0]
    assert lines[1].startswith("🟢") and lines[1].endswith("**il modello scelto**")
    _model(at, "llama3.2:latest")
    lines = [t for t in _texts(at) if "`llama3.2:latest`" in t or "`gpt-oss:20b`" in t]
    assert lines[0].startswith("🟢") and lines[1].startswith("⚪")
    assert rete.asked() == [DOPEY]  # cambiare modello non chiede niente


def test_server_that_does_not_say(monkeypatch):
    rete = Rete(**{"192.168.1.151:11434": FakeSession(
        {("get", "/v1/models"): FakeResponse(200, V1_NO_STATUS)})})
    lists = {**LISTS, DOPEY: {"models": ["modello-a", "modello-b"], "kind": "openai",
                              "error": "", "vision": {}}}
    at, _ = _sidebar(monkeypatch, rete, lists=lists)
    _server(at, "🤖 Ollama · Dopey")
    _refresh_models(at)
    assert _has(at, SERVER_DOES_NOT_SAY) and not _has(at, NOTHING_LOADED)
    assert not _unload_buttons(at)


def test_server_off_when_refreshing_models_asks_no_status(monkeypatch):
    rete = Rete()
    at, _ = _sidebar(monkeypatch, rete, lists={**LISTS, DOPEY: OFF_LIST})
    _server(at, "🤖 Ollama · Dopey")
    _refresh_models(at)
    assert rete.loaded_calls == [] and _has(at, NEVER_ASKED)


def test_server_off_from_the_box_button_is_one_quiet_line(monkeypatch):
    rete = Rete()
    at, _ = _sidebar(monkeypatch, rete)
    _server(at, "🤖 Ollama · Dopey")
    _refresh_status(at)
    assert _has(at, "Stato non disponibile: 192.168.1.151:11434 non risponde")
    assert not at.sidebar.error and not at.error


def test_args_and_preset_do_not_end_up_in_the_session(monkeypatch):
    rete = Rete(**{"192.168.1.21:8080": _unsloth(V1_FOUR_STATES),
                   "192.168.1.21:11434": _unsloth(V1_FOUR_STATES)})
    at, _ = _sidebar(monkeypatch, rete)
    _refresh_models(at)
    assert _has(at, f"`{NEMOTRON}`") and _has(at, "si sta caricando")
    assert not _has(at, f"`{QWEN}`") and not _has(at, f"`{INKLING}`")  # sleeping, unloaded
    state = at.session_state.filtered_state
    dumped = json.dumps({k: state[k] for k in state}, default=str)
    assert NEMOTRON in dumped  # lo stato c'è
    for secret in (SEGRETO, "preset", "args", "ctx-size", "57971"):
        assert secret not in dumped
    assert not any(SEGRETO in t or "ctx-size" in t for t in _texts(at))


def test_key_goes_to_the_chosen_server_and_not_to_the_sibling(monkeypatch):
    rete = Rete(**{"192.168.1.21:8080": _unsloth(V1_NOTHING), "192.168.1.21:11434": _ollama()})
    at, _ = _sidebar(monkeypatch, rete)
    [w for w in at.sidebar.text_input if w.label.startswith("API Key")][0].set_value("segreta").run()
    _refresh_models(at)
    assert [(c["base_url"], c["api_key"]) for c in rete.loaded_calls] == [
        (LLAMA_SERVER, "segreta"), (OLLAMA, "")]
    assert rete.servers["192.168.1.21:8080"].calls[0]["headers"] == {
        "Authorization": "Bearer segreta"}
    assert "headers" not in rete.servers["192.168.1.21:11434"].calls[0]


def test_blocked_address_in_the_sidebar(monkeypatch):
    rete = Rete()
    monkeypatch.setattr("config.settings.load_remote_servers_config", lambda *a, **k: None)
    at, listed = _sidebar(monkeypatch, rete, config=None)
    [w for w in at.sidebar.text_input if w.label == "Host"][0].set_value(METADATA).run()
    _refresh_models(at)
    assert listed == [] and rete.loaded_calls == []
    _refresh_status(at)  # la funzione vera rifiuta l'indirizzo prima di ogni richiesta
    assert len(rete.loaded_calls) == 1 and rete.servers["169.254.169.254"].calls == []
    assert _has(at, "indirizzo bloccato per sicurezza")


def test_cloud_has_no_box_and_asks_nothing(monkeypatch):
    rete = Rete()
    at, listed = _sidebar(monkeypatch, rete, connection_type="Cloud provider")
    at.run()
    assert not _has(at, "In memoria sul server") and not _has(at, VISION_MARK)
    assert not [b for b in at.sidebar.button if "Aggiorna stato" in b.label]
    assert not _unload_buttons(at)
    assert rete.loaded_calls == [] and rete.unload_calls == [] and listed == []


def test_no_refresh_button_still_has_the_box(monkeypatch):
    config = {**CONFIG, "settings": {"show_refresh_button": False}}
    rete = Rete(**{"192.168.1.21:8080": _unsloth(V1_NOTHING), "192.168.1.21:11434": _ollama()})
    at, _ = _sidebar(monkeypatch, rete, config=config)
    assert _has(at, NEVER_ASKED) and rete.loaded_calls == []
    _refresh_status(at)
    assert _has(at, NOTHING_LOADED)


# === B. la sidebar: scaricare ========================================================

def test_unload_on_llama_server_then_one_status_request(monkeypatch):
    unsloth = _unsloth(_v1(**{NEMOTRON: "loaded", QWEN: "unloaded"}))
    rete = Rete(**{"192.168.1.21:8080": unsloth, "192.168.1.21:11434": _ollama()})
    at, _ = _sidebar(monkeypatch, rete)
    _refresh_models(at)
    assert len(_unload_buttons(at)) == 1 and _has(at, UNLOAD_WARNING)
    assert UNLOAD_WARNING == "Se qualcun altro lo sta usando, la sua risposta si interrompe."

    unsloth.routes[("get", "/v1/models")] = FakeResponse(200, V1_NOTHING)  # dopo lo sgancio
    before = len(rete.loaded_calls)
    _click(at, UNLOAD_LABEL)
    assert rete.unload_calls == [
        {"base_url": LLAMA_SERVER, "model": NEMOTRON, "kind": "openai", "api_key": ""}]
    posts = [c for c in unsloth.calls if c["method"] == "post"]
    assert [(c["path"], c["json"]) for c in posts] == [("/models/unload", {"model": NEMOTRON})]
    assert rete.asked()[before:] == [LLAMA_SERVER, OLLAMA]  # lo stato richiesto una volta
    assert _has(at, f"✅ `{NEMOTRON}` scaricato dalla memoria.")
    assert _has(at, NOTHING_LOADED) and not _unload_buttons(at) and not _has(at, UNLOAD_WARNING)
    at.run()
    assert len(rete.unload_calls) == 1  # un ridisegno non rimanda il comando

    _refresh_status(at)
    assert not _has(at, "scaricato dalla memoria")  # l'esito vale fino al prossimo stato


def test_unload_on_ollama_sends_keep_alive_zero(monkeypatch):
    ollama = _ollama(PS_LLAMA32)
    rete = Rete(**{"192.168.1.151:11434": ollama})
    at, _ = _sidebar(monkeypatch, rete)
    _server(at, "🤖 Ollama · Dopey")
    [w for w in at.sidebar.text_input if w.label.startswith("API Key")][0].set_value("segreta").run()
    _refresh_models(at)
    ollama.routes[("get", "/api/ps")] = FakeResponse(200, {"models": []})
    _click(at, UNLOAD_LABEL)
    posts = [c for c in ollama.calls if c["method"] == "post"]
    assert [(c["path"], c["json"]) for c in posts] == [
        ("/api/generate", {"model": "llama3.2:latest", "keep_alive": 0})]
    assert posts[0]["headers"] == {"Authorization": "Bearer segreta"}
    assert _has(at, "✅ `llama3.2:latest` scaricato dalla memoria.") and _has(at, NOTHING_LOADED)


def test_two_models_two_buttons_each_unloads_its_own(monkeypatch):
    ollama = _ollama(PS_LLAMA32, PS_GPT_OSS)
    rete = Rete(**{"192.168.1.151:11434": ollama})
    at, _ = _sidebar(monkeypatch, rete)
    _server(at, "🤖 Ollama · Dopey")
    _refresh_models(at)
    assert len(_unload_buttons(at)) == 2
    ollama.routes[("get", "/api/ps")] = FakeResponse(200, {"models": [PS_LLAMA32]})
    _click(at, UNLOAD_LABEL, nth=1)
    assert rete.unload_calls[0]["model"] == "gpt-oss:20b"
    assert len(_unload_buttons(at)) == 1 and _has(at, "`llama3.2:latest`")


@pytest.mark.parametrize("answer, wanted", [
    (connection_refused(), "non scaricato: 192.168.1.21:8080 non risponde"),
    (FakeResponse(401, {}), "non scaricato: 192.168.1.21:8080 chiede una chiave (401)"),
    (FakeResponse(404, {}), "non scaricato: 192.168.1.21:8080 non conosce il comando"),
])
def test_failed_unload_is_one_line_that_says_why(monkeypatch, answer, wanted):
    unsloth = _unsloth(_v1(**{NEMOTRON: "loaded"}))
    unsloth.routes[("post", "/models/unload")] = answer
    rete = Rete(**{"192.168.1.21:8080": unsloth, "192.168.1.21:11434": _ollama()})
    at, _ = _sidebar(monkeypatch, rete)
    _refresh_models(at)
    _click(at, UNLOAD_LABEL)
    assert _has(at, "⚠️") and _has(at, wanted)
    assert len(_unload_buttons(at)) == 1  # è ancora in memoria, il pulsante resta
    assert not at.sidebar.error and not at.error


def test_unload_accepted_but_still_loaded_is_said(monkeypatch):
    waits = []
    monkeypatch.setattr("ui.sidebar.loaded_models._pause", waits.append)
    unsloth = _unsloth(_v1(**{NEMOTRON: "loaded"}))
    rete = Rete(**{"192.168.1.21:8080": unsloth, "192.168.1.21:11434": _ollama()})
    at, _ = _sidebar(monkeypatch, rete)
    _refresh_models(at)
    before = len(rete.loaded_calls)
    _click(at, UNLOAD_LABEL)  # il finto dice success, ma lo stato non cambia mai
    assert _has(at, "risulta ancora in memoria")
    assert waits == [1.0, 2.0]  # riletto due volte prima di dirlo, poi basta
    assert rete.asked()[before:].count(LLAMA_SERVER) == 3
    assert len(rete.unload_calls) == 1  # il comando parte una volta sola


def test_server_that_says_loaded_for_a_moment_after_the_unload(monkeypatch):
    """Visto sulla Precision (10/12/2026): subito dopo /models/unload il
    llama-server può dire ancora «loaded»; un secondo dopo dice «unloaded»."""
    unsloth = _unsloth(_v1(**{NEMOTRON: "loaded"}))
    rete = Rete(**{"192.168.1.21:8080": unsloth, "192.168.1.21:11434": _ollama()})
    waits = []

    def sleep(seconds):
        waits.append(seconds)
        unsloth.routes[("get", "/v1/models")] = FakeResponse(200, V1_NOTHING)

    monkeypatch.setattr("ui.sidebar.loaded_models._pause", sleep)
    at, _ = _sidebar(monkeypatch, rete)
    _refresh_models(at)
    _click(at, UNLOAD_LABEL)
    assert waits == [1.0]
    assert _has(at, f"✅ `{NEMOTRON}` scaricato dalla memoria.") and _has(at, NOTHING_LOADED)
    assert not _has(at, "risulta ancora in memoria") and not _unload_buttons(at)


def test_failed_unload_does_not_wait(monkeypatch):
    waits = []
    monkeypatch.setattr("ui.sidebar.loaded_models._pause", waits.append)
    unsloth = _unsloth(_v1(**{NEMOTRON: "loaded"}))
    unsloth.routes[("post", "/models/unload")] = FakeResponse(404, {})
    rete = Rete(**{"192.168.1.21:8080": unsloth, "192.168.1.21:11434": _ollama()})
    at, _ = _sidebar(monkeypatch, rete)
    _refresh_models(at)
    _click(at, UNLOAD_LABEL)
    assert waits == [] and _has(at, "non scaricato")


# === C. la sidebar: la voce sorella ==================================================

def test_sibling_with_a_model_in_memory_is_said_and_can_be_unloaded(monkeypatch):
    ollama = _ollama(PS_LLAMA32)
    unsloth = _unsloth(V1_NOTHING)
    rete = Rete(**{"192.168.1.21:8080": unsloth, "192.168.1.21:11434": ollama})
    at, _ = _sidebar(monkeypatch, rete)
    _refresh_models(at)
    assert rete.loaded_calls[1] == {"base_url": OLLAMA, "api_key": "", "kind": "", "timeout": 3}
    assert _has(at, NOTHING_LOADED)
    assert _has(at, "⚠️ Sulla stessa macchina, «Ollama · P6000» ha in memoria "
                    "`llama3.2:latest` (6,0 GB)")
    assert len(_unload_buttons(at)) == 1 and _has(at, UNLOAD_WARNING)

    ollama.routes[("get", "/api/ps")] = FakeResponse(200, {"models": []})
    _click(at, UNLOAD_LABEL)
    assert rete.unload_calls == [
        {"base_url": OLLAMA, "model": "llama3.2:latest", "kind": "ollama", "api_key": ""}]
    assert [c["path"] for c in ollama.calls if c["method"] == "post"] == ["/api/generate"]
    assert not [c for c in unsloth.calls if c["method"] == "post"]  # al server scelto niente
    assert _has(at, "✅ `llama3.2:latest` scaricato dalla memoria.")
    assert _has(at, "Sulla stessa macchina, «Ollama · P6000» non ha modelli in memoria.")
    assert not _unload_buttons(at)


def test_sibling_seen_from_the_other_side(monkeypatch):
    rete = Rete(**{"192.168.1.21:8080": _unsloth(_v1(**{NEMOTRON: "loaded"})),
                   "192.168.1.21:11434": _ollama()})
    at, _ = _sidebar(monkeypatch, rete)
    _server(at, "🚀 Ollama · P6000")
    _refresh_models(at)
    assert rete.asked() == [OLLAMA, LLAMA_SERVER]
    assert _has(at, f"⚠️ Sulla stessa macchina, «Unsloth · P6000» ha in memoria `{NEMOTRON}`")
    assert not _has(at, "GB")  # il llama-server non dice quanta memoria: non si inventa
    _click(at, UNLOAD_LABEL)
    assert rete.unload_calls[0] == {"base_url": LLAMA_SERVER, "model": NEMOTRON,
                                    "kind": "openai", "api_key": ""}


def test_sibling_off_is_one_line_and_no_red_error(monkeypatch):
    rete = Rete(**{"192.168.1.21:8080": _unsloth(V1_NOTHING)})  # l'Ollama della Precision è spento
    at, _ = _sidebar(monkeypatch, rete)
    _refresh_models(at)
    lines = [t for t in _texts(at) if "Sulla stessa macchina" in t]
    assert lines == ["Sulla stessa macchina, «Ollama · P6000» non risponde."]
    assert not at.sidebar.error and not at.error and not at.sidebar.warning
    assert _has(at, NOTHING_LOADED)  # il server scelto si vede lo stesso


def test_no_sibling_no_extra_request_and_no_line(monkeypatch):
    rete = Rete(**{"192.168.1.151:11434": _ollama()})
    at, _ = _sidebar(monkeypatch, rete)
    _server(at, "🤖 Ollama · Dopey")
    _refresh_models(at)
    assert rete.asked() == [DOPEY] and not _has(at, "Sulla stessa macchina")


def test_typed_address_has_no_sibling_even_on_the_same_host(monkeypatch):
    rete = Rete(**{"192.168.1.21:1234": _ollama(), "192.168.1.21:11434": _ollama(PS_LLAMA32)})
    lists = {**LISTS, "http://192.168.1.21:1234/v1": OLLAMA_LIST}
    at, _ = _sidebar(monkeypatch, rete, lists=lists)
    _server(at, "✏️ Inserisci manualmente...")
    [w for w in at.sidebar.text_input if w.label == "Host"][0].set_value(
        "http://192.168.1.21:1234/v1").run()
    _refresh_models(at)
    assert rete.asked() == ["http://192.168.1.21:1234/v1"]
    assert not _has(at, "Sulla stessa macchina")


def test_sibling_never_stops_the_model_choice(monkeypatch):
    """È un avviso: il modello scelto e l'indirizzo restano quelli."""
    rete = Rete(**{"192.168.1.21:8080": _unsloth(V1_NOTHING),
                   "192.168.1.21:11434": _ollama(PS_LLAMA32)})
    at, _ = _sidebar(monkeypatch, rete)
    _refresh_models(at)
    _model(at, QWEN)
    assert at.session_state["_out"] == {"model": QWEN, "base_url": LLAMA_SERVER}


# === D. le immagini dall'elenco di Ollama ============================================

TAGS_WITH_CAPABILITIES = {"models": [
    {"name": "gemma3:4b", "capabilities": ["completion", "vision"]},
    {"name": "llama3.2:latest", "capabilities": ["completion", "tools"]},
    {"name": "vecchio:latest"},
]}
TAGS_PLAIN = {"models": [{"name": "gemma3:4b"}, {"name": "llama3.2:latest"}]}


def test_capabilities_in_api_tags_say_who_reads_images_without_api_show():
    s = FakeSession({("get", "/api/tags"): FakeResponse(200, TAGS_WITH_CAPABILITIES)})
    got = fetch_remote_models(OLLAMA, session=s)
    assert got["kind"] == "ollama"
    assert got["models"] == ["gemma3:4b", "llama3.2:latest", "vecchio:latest"]
    assert got["vision"] == {"gemma3:4b": True, "llama3.2:latest": False}  # «vecchio»: non si sa
    assert _paths(s) == [("get", "/api/tags")]


def test_api_tags_without_capabilities_says_nothing():
    s = FakeSession({("get", "/api/tags"): FakeResponse(200, TAGS_PLAIN)})
    assert fetch_remote_models(OLLAMA, session=s)["vision"] == {}


@pytest.mark.parametrize("capabilities", ["vision", None, {"vision": True}, 3])
def test_capabilities_that_are_not_a_list_say_nothing(capabilities):
    tags = {"models": [{"name": "strano:latest", "capabilities": capabilities}]}
    s = FakeSession({("get", "/api/tags"): FakeResponse(200, tags)})
    assert fetch_remote_models(OLLAMA, session=s)["vision"] == {}


class Show:
    """/api/show finto: conta le richieste."""

    def __init__(self, answers=None):
        self.answers = answers or {}
        self.calls = []

    def __call__(self, base_url, model, api_key="", timeout=5, session=None):
        self.calls.append((base_url, model))
        return self.answers.get((base_url, model))


def _verdict_sidebar(monkeypatch, show, lists, connection_type="Remote host", local=None):
    monkeypatch.setattr("ui.file_upload.fetch_model_vision", show)
    monkeypatch.setattr("config.settings.load_remote_servers_config", lambda *a, **k: CONFIG)
    monkeypatch.setattr(core, "fetch_remote_models",
                        lambda base_url, api_key="", timeout=10, session=None: lists[base_url])
    if local is not None:
        monkeypatch.setattr("ui.sidebar.llm_config.fetch_local_models", local)

    def script():
        import streamlit as st

        from ui.file_upload import images_verdict
        from ui.sidebar.llm_config import render_llm_config

        out = render_llm_config()
        st.session_state["_verdict"] = images_verdict(out[0], out[3], out[4], out[2])
        st.session_state["_out"] = {"model": out[3], "base_url": out[4]}

    at = AppTest.from_function(script, default_timeout=30)
    at.session_state["connection_type"] = connection_type
    at.run()
    assert not at.exception, at.exception
    return at


def test_ollama_list_with_capabilities_decides_and_api_show_is_not_asked(monkeypatch):
    show = Show({(DOPEY, "gemma3:4b"): False, (DOPEY, "llama3.2:latest"): True})  # direbbe il contrario
    lists = {**LISTS, DOPEY: {"models": ["gemma3:4b", "llama3.2:latest"], "kind": "ollama",
                              "error": "", "vision": {"gemma3:4b": True, "llama3.2:latest": False}}}
    at = _verdict_sidebar(monkeypatch, show, lists)
    _server(at, "🤖 Ollama · Dopey")
    _refresh_models(at)
    assert at.session_state["_verdict"] == (True, "server")
    _model(at, "llama3.2:latest")
    assert at.session_state["_verdict"] == (False, "server")
    assert show.calls == []


def test_server_still_wins_against_the_name_with_capabilities(monkeypatch):
    lists = {**LISTS, DOPEY: {"models": ["llava:latest", "senza-nome-noto:latest"],
                              "kind": "ollama", "error": "",
                              "vision": {"llava:latest": False, "senza-nome-noto:latest": True}}}
    at = _verdict_sidebar(monkeypatch, Show(), lists)
    _server(at, "🤖 Ollama · Dopey")
    _refresh_models(at)
    assert at.session_state["_verdict"] == (False, "server")  # contro il nome «llava»
    _model(at, "senza-nome-noto:latest")
    assert at.session_state["_verdict"] == (True, "server")


def test_ollama_list_without_capabilities_goes_through_api_show(monkeypatch):
    show = Show({(DOPEY, "gemma3:4b"): True})
    lists = {**LISTS, DOPEY: {"models": ["gemma3:4b", "llama3.2:latest"], "kind": "ollama",
                              "error": "", "vision": {}}}
    at = _verdict_sidebar(monkeypatch, show, lists)
    _server(at, "🤖 Ollama · Dopey")
    _refresh_models(at)
    assert at.session_state["_verdict"] == (True, "server")
    assert show.calls == [(DOPEY, "gemma3:4b")]
    at.run()
    assert len(show.calls) == 1  # ricordata


def test_one_model_without_capabilities_in_a_list_that_has_them_asks_api_show(monkeypatch):
    show = Show({(DOPEY, "vecchio:latest"): None})
    lists = {**LISTS, DOPEY: {"models": ["vecchio:latest", "gemma3:4b"], "kind": "ollama",
                              "error": "", "vision": {"gemma3:4b": True}}}
    at = _verdict_sidebar(monkeypatch, show, lists)
    _server(at, "🤖 Ollama · Dopey")
    _refresh_models(at)
    assert show.calls == [(DOPEY, "vecchio:latest")]
    assert at.session_state["_verdict"] == (False, "names")  # non si sa: decide il nome


# === D. «Local (Ollama)» via HTTP ====================================================

def test_local_list_comes_from_api_tags_in_the_same_order():
    s = FakeSession({("get", "/api/tags"): FakeResponse(200, TAGS_WITH_CAPABILITIES)})
    got = fetch_local_models(LOCAL, session=s, fallback=lambda: pytest.fail("non serve"))
    assert got == {"models": ["gemma3:4b", "llama3.2:latest", "vecchio:latest"], "kind": "ollama",
                   "vision": {"gemma3:4b": True, "llama3.2:latest": False},
                   "chat": {"gemma3:4b": True, "llama3.2:latest": True}, "source": "http"}
    assert _paths(s) == [("get", "/api/tags")] and s.calls[0]["timeout"] == 5


@pytest.mark.parametrize("routes", [
    {("get", "/api/tags"): connection_refused()},
    {("get", "/api/tags"): requests.Timeout("lento")},
    {("get", "/api/tags"): FakeResponse(200, {"models": []})},
    {},  # 404 a tutti e due gli indirizzi
])
def test_local_falls_back_to_ollama_list(routes):
    got = fetch_local_models(LOCAL, session=FakeSession(routes),
                             fallback=lambda: ["llama3.2:latest", "gemma3:4b"])
    assert got == {"models": ["llama3.2:latest", "gemma3:4b"], "kind": "", "vision": {},
                   "chat": {}, "source": "ollama list"}


def test_local_fallback_of_series_is_ollama_list(monkeypatch):
    monkeypatch.setattr(llm, "get_local_ollama_models", lambda: ["dal-comando:latest"])
    got = fetch_local_models(LOCAL, session=FakeSession({("get", "/api/tags"): connection_refused()}))
    assert got["models"] == ["dal-comando:latest"] and got["source"] == "ollama list"


def test_local_with_nothing_anywhere_is_empty():
    got = fetch_local_models(LOCAL, session=FakeSession(), fallback=lambda: [])
    assert got["models"] == [] and got["source"] == "ollama list"


class LocalList:
    def __init__(self, answer):
        self.answer = answer
        self.calls = []

    def __call__(self, base_url, timeout=5, session=None, fallback=None):
        self.calls.append(base_url)
        return self.answer


LOCAL_HTTP = {"models": ["gemma3:4b", "llama3.2:latest", "vecchio:latest"], "kind": "ollama",
              "vision": {"gemma3:4b": True, "llama3.2:latest": False}, "source": "http"}


def test_local_sidebar_asks_the_list_once_not_at_every_redraw(monkeypatch):
    local = LocalList(LOCAL_HTTP)
    rete = Rete()
    at, _ = _sidebar(monkeypatch, rete, connection_type="Local (Ollama)", local=local)
    menu = [w for w in at.sidebar.selectbox if w.label == "Modello"][0]
    assert menu.options == LOCAL_HTTP["models"] and menu.value == "gemma3:4b"
    for _ in range(3):
        at.run()
    assert local.calls == [LOCAL]  # prima «ollama list» partiva a ogni ridisegno
    assert rete.loaded_calls == [] and _has(at, NEVER_ASKED)


def test_local_refresh_asks_list_and_status_and_the_verdict_needs_no_api_show(monkeypatch):
    show = Show()
    local = LocalList(LOCAL_HTTP)
    rete = Rete(**{"localhost:11434": _ollama(PS_LLAMA32)})
    monkeypatch.setattr("ui.sidebar.loaded_models.fetch_loaded_models", rete.fetch_loaded)
    at = _verdict_sidebar(monkeypatch, show, LISTS, connection_type="Local (Ollama)", local=local)
    assert at.session_state["_verdict"] == (True, "server") and show.calls == []
    _click(at, "🔄 Aggiorna")
    assert local.calls == [LOCAL, LOCAL]
    assert rete.loaded_calls == [{"base_url": LOCAL, "api_key": "", "kind": "ollama", "timeout": 5}]
    assert _has(at, "`llama3.2:latest`") and not _has(at, "Sulla stessa macchina")
    _model(at, "llama3.2:latest")
    assert at.session_state["_verdict"] == (False, "server")
    _model(at, "vecchio:latest")
    assert show.calls == [(LOCAL, "vecchio:latest")]  # solo chi nell'elenco non lo dice


def test_local_from_ollama_list_keeps_asking_api_show(monkeypatch):
    show = Show({(LOCAL, "gemma3:4b"): True})
    local = LocalList({"models": ["gemma3:4b"], "kind": "", "vision": {}, "source": "ollama list"})
    at = _verdict_sidebar(monkeypatch, show, LISTS, connection_type="Local (Ollama)", local=local)
    assert at.session_state["_verdict"] == (True, "server") and show.calls == [(LOCAL, "gemma3:4b")]


def test_local_list_arrives_at_startup_even_when_the_session_starts_empty(monkeypatch):
    """app.py apre la sessione con models_local = []: prima della 1.22.0 con
    quella chiave già presente l'elenco non arrivava mai al menu, che restava
    un campo di testo fino al primo «🔄 Aggiorna»."""
    local = LocalList(LOCAL_HTTP)
    monkeypatch.setattr("ui.sidebar.llm_config.fetch_local_models", local)

    def script():
        from ui.sidebar.llm_config import render_llm_config

        render_llm_config()

    at = AppTest.from_function(script, default_timeout=30)
    at.session_state["connection_type"] = "Local (Ollama)"
    at.session_state["models_local"] = []  # come DEFAULTS di app.py
    at.run()
    assert not at.exception, at.exception
    assert [w for w in at.sidebar.selectbox if w.label == "Modello"][0].options == LOCAL_HTTP["models"]
    at.run()
    assert local.calls == [LOCAL]


def test_local_with_no_list_asks_once_and_not_again(monkeypatch):
    local = LocalList({"models": [], "kind": "", "vision": {}, "source": "ollama list"})
    at, _ = _sidebar(monkeypatch, Rete(), connection_type="Local (Ollama)", local=local)
    for _ in range(3):
        at.run()
    assert local.calls == [LOCAL]  # l'elenco vuoto si ricorda: si richiede con «🔄 Aggiorna»
    _click(at, "🔄 Aggiorna")
    assert local.calls == [LOCAL, LOCAL]


def test_local_with_no_list_keeps_the_text_field(monkeypatch):
    local = LocalList({"models": [], "kind": "", "vision": {}, "source": "ollama list"})
    at, _ = _sidebar(monkeypatch, Rete(), connection_type="Local (Ollama)", local=local)
    assert [w for w in at.sidebar.text_input if w.label == "Modello"][0].value == "llama3.2"
    assert not [w for w in at.sidebar.selectbox if w.label == "Modello"]


# === D. la riga «🖼️ legge le immagini» ===============================================

def test_vision_mark_text():
    assert VISION_MARK == "🖼️ legge le immagini"


def test_mark_under_the_model_only_when_the_server_said_yes(monkeypatch):
    rete = Rete(**{"192.168.1.21:8080": _unsloth(V1_NOTHING), "192.168.1.21:11434": _ollama()})
    lists = {**LISTS, LLAMA_SERVER: {**UNSLOTH_LIST, "models": [QWEN, "solo-testo", "non-dice"],
                                     "vision": {QWEN: True, "solo-testo": False}}}
    at, _ = _sidebar(monkeypatch, rete, lists=lists)
    assert not _has(at, VISION_MARK)  # prima dell'elenco non si sa: niente
    _refresh_models(at)
    assert _texts(at).count(VISION_MARK) == 1
    _model(at, "solo-testo")
    assert not _has(at, VISION_MARK)  # non le legge: niente
    _model(at, "non-dice")
    assert not _has(at, VISION_MARK)  # non si sa: niente
    _model(at, QWEN)
    assert _has(at, VISION_MARK)


def test_mark_does_not_change_the_menu_or_its_keys(monkeypatch):
    rete = Rete(**{"192.168.1.21:8080": _unsloth(V1_NOTHING), "192.168.1.21:11434": _ollama()})
    at, _ = _sidebar(monkeypatch, rete)
    _refresh_models(at)
    menu = [w for w in at.sidebar.selectbox if w.label == "Modello"][0]
    assert menu.options == UNSLOTH_LIST["models"]  # nessun segno dentro le voci
    assert menu.key == f"model_select_remote::{LLAMA_SERVER}"
    _model(at, GEMMA)
    assert at.session_state["_out"]["model"] == GEMMA
    assert at.session_state[f"model_select_remote::{LLAMA_SERVER}"] == GEMMA


def test_mark_for_local_and_its_menu_key(monkeypatch):
    at, _ = _sidebar(monkeypatch, Rete(), connection_type="Local (Ollama)",
                     local=LocalList(LOCAL_HTTP))
    menu = [w for w in at.sidebar.selectbox if w.label == "Modello"][0]
    assert menu.key == "model_select" and menu.options == LOCAL_HTTP["models"]
    assert _has(at, VISION_MARK)  # gemma3:4b
    _model(at, "llama3.2:latest")
    assert not _has(at, VISION_MARK)
    _model(at, "vecchio:latest")
    assert not _has(at, VISION_MARK)


def test_mark_never_asks_the_server(monkeypatch):
    show = Show()
    monkeypatch.setattr("ui.file_upload.fetch_model_vision", show)
    lists = {**LISTS, DOPEY: {"models": ["gemma3:4b"], "kind": "ollama", "error": "", "vision": {}}}
    rete = Rete(**{"192.168.1.151:11434": _ollama()})
    at, _ = _sidebar(monkeypatch, rete, lists=lists)
    _server(at, "🤖 Ollama · Dopey")
    _refresh_models(at)
    at.run()
    assert show.calls == [] and not _has(at, VISION_MARK)


# === Le immagini restano in casa (v1.21.0, non cambia) ===============================

def test_images_still_never_leave_home_even_with_capabilities():
    source = open("app.py", encoding="utf-8").read()
    block = source.split("can_use_images = (", 1)[1].split(")\n", 1)[0]
    assert "outside" in block and "images_verdict" in block


# === Seguito · i modelli che non rispondono (embedding) ==============================
# Il portatile di Gilles (10/12/2026): il primo dell'elenco è embeddinggemma-2:latest,
# con ["embedding", "vision", "audio"]: non risponde alle domande, ma dichiara «vision».

EMBED = "embeddinggemma-2:latest"
TAGS_EMBEDDING_FIRST = {"models": [
    {"name": EMBED, "capabilities": ["embedding", "vision", "audio"]},
    {"name": "nomic-embed-text:latest", "capabilities": ["embedding"]},
    {"name": "llama3.2:3b", "capabilities": ["completion", "tools"]},
    {"name": "gemma3:4b", "capabilities": ["completion", "vision"]},
]}
NAMES_EMBEDDING_FIRST = [m["name"] for m in TAGS_EMBEDDING_FIRST["models"]]
CHAT_EMBEDDING_FIRST = {EMBED: False, "nomic-embed-text:latest": False,
                        "llama3.2:3b": True, "gemma3:4b": True}
VISION_EMBEDDING_FIRST = {EMBED: True, "nomic-embed-text:latest": False,
                          "llama3.2:3b": False, "gemma3:4b": True}
LOCAL_EMBEDDING_FIRST = {"models": NAMES_EMBEDDING_FIRST, "kind": "ollama",
                         "vision": VISION_EMBEDDING_FIRST, "chat": CHAT_EMBEDDING_FIRST,
                         "source": "http"}
REMOTE_EMBEDDING_FIRST = {"models": NAMES_EMBEDDING_FIRST, "kind": "ollama", "error": "",
                          "vision": VISION_EMBEDDING_FIRST, "chat": CHAT_EMBEDDING_FIRST}


def _menu(at):
    return [w for w in at.sidebar.selectbox if w.label == "Modello"][0]


def test_api_tags_says_who_answers_questions():
    s = FakeSession({("get", "/api/tags"): FakeResponse(200, TAGS_EMBEDDING_FIRST)})
    got = fetch_remote_models(OLLAMA, session=s)
    assert got["models"] == NAMES_EMBEDDING_FIRST  # l'elenco e l'ordine non cambiano
    assert got["chat"] == CHAT_EMBEDDING_FIRST and got["vision"] == VISION_EMBEDDING_FIRST
    assert _paths(s) == [("get", "/api/tags")]


def test_lists_without_capabilities_say_nothing_about_who_answers():
    s = FakeSession({("get", "/api/tags"): FakeResponse(200, TAGS_PLAIN)})
    assert fetch_remote_models(OLLAMA, session=s)["chat"] == {}
    s = FakeSession({("get", "/v1/models"): FakeResponse(200, V1_FOUR_STATES)})
    assert fetch_remote_models(LLAMA_SERVER, session=s)["chat"] == {}  # un llama-server non lo dice
    assert fetch_remote_models(OLLAMA, session=FakeSession())["chat"] == {}  # elenco non arrivato


def test_first_chat_index():
    first = llm.first_chat_index
    assert first(NAMES_EMBEDDING_FIRST, CHAT_EMBEDDING_FIRST) == 2
    assert first(NAMES_EMBEDDING_FIRST, {}) == 0 and first(NAMES_EMBEDDING_FIRST, None) == 0
    assert first(NAMES_EMBEDDING_FIRST, {n: False for n in NAMES_EMBEDDING_FIRST}) == 0
    assert first(["non-dice", "risponde"], {"risponde": True}) == 1
    assert first([], CHAT_EMBEDDING_FIRST) == 0


def test_local_opens_on_the_first_model_that_answers_not_on_an_embedding(monkeypatch):
    at, _ = _sidebar(monkeypatch, Rete(), connection_type="Local (Ollama)",
                     local=LocalList(LOCAL_EMBEDDING_FIRST))
    assert _menu(at).options == NAMES_EMBEDDING_FIRST  # gli embedding restano nel menu, al loro posto
    assert _menu(at).value == "llama3.2:3b"
    assert at.session_state["_out"]["model"] == "llama3.2:3b"


def test_remote_ollama_opens_on_the_first_model_that_answers(monkeypatch):
    rete = Rete(**{"192.168.1.151:11434": _ollama()})
    at, _ = _sidebar(monkeypatch, rete, lists={**LISTS, DOPEY: REMOTE_EMBEDDING_FIRST})
    _server(at, "🤖 Ollama · Dopey")
    _refresh_models(at)
    assert _menu(at).options == NAMES_EMBEDDING_FIRST and _menu(at).value == "llama3.2:3b"
    assert at.session_state["_out"] == {"model": "llama3.2:3b", "base_url": DOPEY}


def test_without_capabilities_the_menu_still_opens_on_the_first(monkeypatch):
    from_command = {**LOCAL_EMBEDDING_FIRST, "kind": "", "vision": {}, "chat": {},
                    "source": "ollama list"}
    at, _ = _sidebar(monkeypatch, Rete(), connection_type="Local (Ollama)",
                     local=LocalList(from_command))
    assert _menu(at).value == EMBED
    rete = Rete(**{"192.168.1.151:11434": _ollama()})
    plain = {**REMOTE_EMBEDDING_FIRST, "vision": {}, "chat": {}}
    at, _ = _sidebar(monkeypatch, rete, lists={**LISTS, DOPEY: plain})
    _server(at, "🤖 Ollama · Dopey")
    _refresh_models(at)
    assert _menu(at).value == EMBED


def test_old_list_without_the_chat_field_still_opens_on_the_first(monkeypatch):
    """Un elenco ricordato senza il campo «chat» (o un fetch finto che non lo dà)."""
    rete = Rete(**{"192.168.1.151:11434": _ollama()})
    at, _ = _sidebar(monkeypatch, rete)  # OLLAMA_LIST non ha «chat»
    _server(at, "🤖 Ollama · Dopey")
    _refresh_models(at)
    assert _menu(at).value == "gpt-oss:20b"


def test_when_no_model_answers_the_menu_opens_on_the_first(monkeypatch):
    only = {"models": [EMBED, "nomic-embed-text:latest"], "kind": "ollama",
            "vision": {EMBED: True}, "chat": {EMBED: False, "nomic-embed-text:latest": False},
            "source": "http"}
    at, _ = _sidebar(monkeypatch, Rete(), connection_type="Local (Ollama)", local=LocalList(only))
    assert _menu(at).value == EMBED


def test_openai_server_opens_on_its_first_model_as_before(monkeypatch):
    rete = Rete(**{"192.168.1.21:8080": _unsloth(V1_NOTHING), "192.168.1.21:11434": _ollama()})
    at, _ = _sidebar(monkeypatch, rete)
    _refresh_models(at)
    assert _menu(at).value == INKLING


def test_the_user_choice_in_local_survives_redraw_and_refresh(monkeypatch):
    rete = Rete(**{"localhost:11434": _ollama()})
    at, _ = _sidebar(monkeypatch, rete, connection_type="Local (Ollama)",
                     local=LocalList(LOCAL_EMBEDDING_FIRST))
    _model(at, EMBED)  # l'utente vuole proprio l'embedding: resta
    at.run()
    assert _menu(at).value == EMBED
    _click(at, "🔄 Aggiorna")
    assert _menu(at).value == EMBED and at.session_state["_out"]["model"] == EMBED
    _model(at, "gemma3:4b")
    _click(at, "🔄 Aggiorna")
    at.run()
    assert _menu(at).value == "gemma3:4b"


def test_the_user_choice_in_remote_survives_redraw_refresh_and_server_change(monkeypatch):
    rete = Rete(**{"192.168.1.151:11434": _ollama(), "192.168.1.21:8080": _unsloth(V1_NOTHING),
                   "192.168.1.21:11434": _ollama()})
    at, _ = _sidebar(monkeypatch, rete, lists={**LISTS, DOPEY: REMOTE_EMBEDDING_FIRST})
    _server(at, "🤖 Ollama · Dopey")
    _refresh_models(at)
    _model(at, EMBED)
    at.run()
    assert _menu(at).value == EMBED
    _refresh_models(at)
    assert _menu(at).value == EMBED
    _server(at, "🦙 Unsloth · P6000")
    _refresh_models(at)
    _model(at, QWEN)
    _server(at, "🤖 Ollama · Dopey")
    assert _menu(at).value == EMBED and at.session_state["_out"]["model"] == EMBED
    _server(at, "🦙 Unsloth · P6000")
    assert _menu(at).value == QWEN


def test_no_vision_mark_for_an_embedding_that_declares_vision(monkeypatch):
    at, _ = _sidebar(monkeypatch, Rete(), connection_type="Local (Ollama)",
                     local=LocalList(LOCAL_EMBEDDING_FIRST))
    _model(at, EMBED)
    assert not _has(at, VISION_MARK)  # dichiara «vision», ma non risponde alle domande
    _model(at, "gemma3:4b")
    assert _has(at, VISION_MARK)
    _model(at, "llama3.2:3b")
    assert not _has(at, VISION_MARK)


def test_no_vision_mark_for_an_embedding_on_a_remote_ollama(monkeypatch):
    rete = Rete(**{"192.168.1.151:11434": _ollama()})
    at, _ = _sidebar(monkeypatch, rete, lists={**LISTS, DOPEY: REMOTE_EMBEDDING_FIRST})
    _server(at, "🤖 Ollama · Dopey")
    _refresh_models(at)
    _model(at, EMBED)
    assert not _has(at, VISION_MARK)
    _model(at, "gemma3:4b")
    assert _has(at, VISION_MARK)


def test_vision_mark_stays_when_the_server_does_not_say_who_answers(monkeypatch):
    """Un llama-server non ha «capabilities»: la riga resta com'era."""
    rete = Rete(**{"192.168.1.21:8080": _unsloth(V1_NOTHING), "192.168.1.21:11434": _ollama()})
    at, _ = _sidebar(monkeypatch, rete)
    _refresh_models(at)
    assert _has(at, VISION_MARK)


def test_the_answer_about_images_for_sending_does_not_change(monkeypatch):
    """È solo la riga: per l'invio vale ancora quello che dice il server."""
    show = Show()
    at = _verdict_sidebar(monkeypatch, show, LISTS, connection_type="Local (Ollama)",
                          local=LocalList(LOCAL_EMBEDDING_FIRST))
    _model(at, EMBED)
    assert at.session_state["_verdict"] == (True, "server") and show.calls == []
