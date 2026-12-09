# tests/test_remote_models.py
# DeepAiUG v1.20.0 (giro 18) — il menu dei modelli di un Remote host anche
# quando il server non è Ollama (llama-server, LM Studio, vLLM).
# «Aggiorna modelli» chiede /api/tags e, se lì non c'è l'elenco, /v1/models.
# Server FINTO (tests/fakes_http.py), nessuna rete; conversazioni in tmp_path.
# ============================================================================

import json
import zipfile
from io import BytesIO

import pytest
import requests
from streamlit.testing.v1 import AppTest

import core
from core.egress import classify_destination
from core.llm_client import (
    fetch_remote_models,
    get_remote_models,
    get_remote_ollama_models,
)
from tests.fakes_http import FakeResponse, FakeSession, connection_refused
from ui.file_upload import is_vision_model

OLLAMA = "http://192.168.1.21:11434/v1"
LLAMA_SERVER = "http://192.168.1.21:8080/v1"

# I tre nomi veri del llama-server della Precision (09/12/2026)
NOMI = [
    "unsloth/Inkling-2-Mini-GGUF:Q4_K_XL",
    "unsloth/Qwen4-35B-A3B-GGUF:Q4_K_M",
    "unsloth/gemma-4-12b-it-GGUF:Q8_K_XL",
]

TAGS = {"models": [{"name": "gpt-oss:20b"}, {"name": "llama3.2:latest"}]}
V1_MODELS = {"object": "list", "data": [{"id": n, "object": "model"} for n in NOMI]}


def _paths(session):
    return [c["path"] for c in session.calls]


# --- Ollama: come prima, una chiamata sola ------------------------------------------

def test_ollama_answers_with_one_call():
    s = FakeSession({("get", "/api/tags"): FakeResponse(200, TAGS)})
    got = fetch_remote_models(OLLAMA, session=s)
    assert got == {"models": ["gpt-oss:20b", "llama3.2:latest"], "kind": "ollama", "error": ""}
    assert _paths(s) == ["/api/tags"]
    assert "headers" not in s.calls[0]  # senza chiave, nessuna intestazione in più
    assert s.calls[0]["timeout"] == 10


def test_ollama_without_models_is_still_one_call():
    s = FakeSession({("get", "/api/tags"): FakeResponse(200, {"models": []})})
    got = fetch_remote_models(OLLAMA, session=s)
    assert got["models"] == [] and got["kind"] == "ollama"
    assert "non elenca nessun modello" in got["error"]
    assert _paths(s) == ["/api/tags"]


@pytest.mark.parametrize("base_url", [
    "http://192.168.1.21:11434/v1",
    "http://192.168.1.21:11434/v1/",
    "http://192.168.1.21:11434",
    "http://192.168.1.21:11434/",
])
def test_address_with_or_without_v1(base_url):
    seen = []

    class Recorder(FakeSession):
        def get(self, url, **kwargs):
            seen.append(url)
            return super().get(url, **kwargs)

    fetch_remote_models(base_url, session=Recorder({("get", "/api/tags"): FakeResponse(200, TAGS)}))
    assert seen == ["http://192.168.1.21:11434/api/tags"]


# --- un server compatibile con OpenAI -----------------------------------------------

def test_openai_compatible_server_404_then_v1_models():
    s = FakeSession({("get", "/v1/models"): FakeResponse(200, V1_MODELS)})  # /api/tags → 404
    got = fetch_remote_models(LLAMA_SERVER, session=s)
    assert got == {"models": NOMI, "kind": "openai", "error": ""}
    assert _paths(s) == ["/api/tags", "/v1/models"]


def test_api_tags_that_is_not_ollama_falls_to_v1_models():
    """200 su /api/tags, ma non è l'elenco di Ollama (una pagina, un altro JSON)."""
    for not_ollama in (FakeResponse(200, raw="<html>"), FakeResponse(200, {"ok": True}),
                       FakeResponse(500, {"error": "x"})):
        s = FakeSession({("get", "/api/tags"): not_ollama,
                         ("get", "/v1/models"): FakeResponse(200, V1_MODELS)})
        assert fetch_remote_models(LLAMA_SERVER, session=s)["models"] == NOMI
        assert _paths(s) == ["/api/tags", "/v1/models"]


def test_old_name_is_an_alias(monkeypatch):
    s = FakeSession({("get", "/v1/models"): FakeResponse(200, V1_MODELS)})
    monkeypatch.setattr("core.llm_client.requests", _RequestsLike(s))
    assert get_remote_models(LLAMA_SERVER) == NOMI
    assert get_remote_ollama_models(LLAMA_SERVER) == NOMI
    assert core.get_remote_ollama_models is get_remote_ollama_models
    assert core.get_remote_models is get_remote_models
    assert core.fetch_remote_models is fetch_remote_models


class _RequestsLike:
    """Il modulo requests finto: get dalla sessione finta, le eccezioni vere."""

    Timeout = requests.Timeout
    RequestException = requests.RequestException

    def __init__(self, session):
        self.get = session.get


# --- quando l'elenco non arriva -----------------------------------------------------

def test_server_off_says_why_and_does_not_ask_twice(capsys):
    s = FakeSession({("get", "/api/tags"): connection_refused(),
                     ("get", "/v1/models"): connection_refused()})
    got = fetch_remote_models(LLAMA_SERVER, session=s)
    assert got["models"] == [] and got["kind"] == ""
    assert "192.168.1.21:8080 non risponde" in got["error"]
    assert "server spento o indirizzo sbagliato" in got["error"]
    assert "a mano" in got["error"]
    assert _paths(s) == ["/api/tags"]


def test_timeout_says_the_seconds():
    s = FakeSession({("get", "/api/tags"): requests.Timeout("read timed out")})
    got = fetch_remote_models(LLAMA_SERVER, timeout=7, session=s)
    assert "non ha risposto entro 7 secondi" in got["error"]
    assert s.calls[0]["timeout"] == 7
    assert _paths(s) == ["/api/tags"]


@pytest.mark.parametrize("bad", [
    FakeResponse(200, raw="<html>non è JSON</html>"),
    FakeResponse(200, {"data": "non una lista"}),
    FakeResponse(200, ["una", "lista"]),
    FakeResponse(200, None),
])
def test_malformed_answer(bad):
    s = FakeSession({("get", "/v1/models"): bad})
    got = fetch_remote_models(LLAMA_SERVER, session=s)
    assert got["models"] == []
    assert "un elenco che non si legge" in got["error"]


def test_malformed_items_are_skipped():
    body = {"data": [{"id": NOMI[0]}, {"senza": "id"}, "testo", {"id": ""}, {"id": 7}, {"id": NOMI[1]}]}
    s = FakeSession({("get", "/v1/models"): FakeResponse(200, body)})
    assert fetch_remote_models(LLAMA_SERVER, session=s)["models"] == NOMI[:2]


def test_neither_list_answers():
    got = fetch_remote_models(LLAMA_SERVER, session=FakeSession())  # 404 e 404
    assert got["models"] == []
    assert "404 a /api/tags e 404 a /v1/models" in got["error"]


# --- la chiave ----------------------------------------------------------------------

class KeyedServer(FakeSession):
    """Un server che vuole «Authorization: Bearer segreta» su ogni percorso."""

    def get(self, url, **kwargs):
        if (kwargs.get("headers") or {}).get("Authorization") != "Bearer segreta":
            self.calls.append({"method": "get", "path": url, **kwargs})
            return FakeResponse(401, {"error": "unauthorized"})
        return super().get(url, **kwargs)


def test_key_is_sent_as_bearer():
    s = KeyedServer({("get", "/v1/models"): FakeResponse(200, V1_MODELS)})
    got = fetch_remote_models(LLAMA_SERVER, api_key="segreta", session=s)
    assert got["models"] == NOMI
    assert [c["headers"] for c in s.calls] == [{"Authorization": "Bearer segreta"}] * 2


def test_key_is_sent_to_ollama_too():
    s = KeyedServer({("get", "/api/tags"): FakeResponse(200, TAGS)})
    assert fetch_remote_models(OLLAMA, api_key="segreta", session=s)["kind"] == "ollama"
    assert len(s.calls) == 1


def test_wrong_key_is_refused():
    s = KeyedServer({("get", "/v1/models"): FakeResponse(200, V1_MODELS)})
    got = fetch_remote_models(LLAMA_SERVER, api_key="sbagliata", session=s)
    assert got["models"] == []
    assert "ha rifiutato la chiave (401)" in got["error"]
    assert "sbagliata" not in got["error"]  # la chiave non finisce nel messaggio


def test_missing_key_is_asked_for():
    s = KeyedServer({("get", "/v1/models"): FakeResponse(200, V1_MODELS)})
    got = fetch_remote_models(LLAMA_SERVER, session=s)
    assert "chiede una chiave (401)" in got["error"]


# --- il blocco SSRF -----------------------------------------------------------------

def test_blocked_address_makes_no_request():
    s = FakeSession({("get", "/api/tags"): FakeResponse(200, TAGS)})
    got = fetch_remote_models("http://169.254.169.254/v1", session=s)
    assert got["models"] == []
    assert "bloccato per sicurezza" in got["error"]
    assert s.calls == []


def test_block_is_checked_for_the_second_call_too(monkeypatch):
    checked = []

    def fake_is_blocked(url):
        checked.append(url)
        return (url.endswith("/v1/models"), "prova")

    monkeypatch.setattr("core.llm_client.is_blocked", fake_is_blocked)
    s = FakeSession({("get", "/v1/models"): FakeResponse(200, V1_MODELS)})
    got = fetch_remote_models(LLAMA_SERVER, session=s)
    assert checked == ["http://192.168.1.21:8080/api/tags", "http://192.168.1.21:8080/v1/models"]
    assert _paths(s) == ["/api/tags"]  # la seconda non è partita
    assert got["models"] == [] and "bloccato per sicurezza (prova)" in got["error"]


# --- la sidebar ---------------------------------------------------------------------

def _sidebar(monkeypatch, answers):
    """La sidebar su «Remote host», senza remote_servers.yaml; fetch finto."""
    calls = []

    def fake_fetch(base_url, api_key="", timeout=10, session=None):
        calls.append({"base_url": base_url, "api_key": api_key, "timeout": timeout})
        return answers[min(len(calls), len(answers)) - 1]

    monkeypatch.setattr(core, "fetch_remote_models", fake_fetch)
    monkeypatch.setattr("config.settings.load_remote_servers_config", lambda *a, **k: None)

    def script():
        from ui.sidebar.llm_config import render_llm_config

        render_llm_config()

    at = AppTest.from_function(script, default_timeout=30)
    at.session_state["connection_type"] = "Remote host"
    at.run()
    assert not at.exception, at.exception
    return at, calls


def _widget(widgets, label):
    return [w for w in widgets if w.label == label]


def _refresh(at):
    [b for b in at.sidebar.button if "Aggiorna modelli" in b.label][0].click().run()
    assert not at.exception, at.exception


def test_sidebar_menu_with_names_and_count(monkeypatch):
    ok = {"models": NOMI, "kind": "openai", "error": ""}
    at, calls = _sidebar(monkeypatch, [ok, {**ok, "models": NOMI + ["nuovo/modello:Q4"]}])
    assert _widget(at.sidebar.text_input, "Modello")  # prima dell'elenco: campo a mano
    _widget(at.sidebar.text_input, "Host")[0].set_value(LLAMA_SERVER)
    _widget(at.sidebar.text_input, "API Key (opzionale)")[0].set_value("segreta").run()
    _refresh(at)
    assert calls == [{"base_url": LLAMA_SERVER, "api_key": "segreta", "timeout": 10}]
    menu = _widget(at.sidebar.selectbox, "Modello")[0]
    assert menu.options == NOMI and menu.value == NOMI[0]
    assert [m.value for m in at.sidebar.metric] == ["3"]
    assert not at.sidebar.warning

    # la scelta resta dopo un altro «Aggiorna»
    menu.set_value(NOMI[2]).run()
    _refresh(at)
    menu = _widget(at.sidebar.selectbox, "Modello")[0]
    assert len(menu.options) == 4 and menu.value == NOMI[2]
    assert [m.value for m in at.sidebar.metric] == ["4"]


def test_sidebar_says_why_when_no_list(monkeypatch):
    why = "Elenco dei modelli non disponibile: 192.168.1.10:11434 non risponde. Scrivi il nome del modello a mano."
    at, _ = _sidebar(monkeypatch, [{"models": [], "kind": "", "error": why}])
    _refresh(at)
    assert [w.value for w in at.sidebar.warning] == [why]
    assert _widget(at.sidebar.text_input, "Modello")  # resta il campo da scrivere
    assert not _widget(at.sidebar.selectbox, "Modello")

    # cambiato il server, quella riga non vale più
    _widget(at.sidebar.text_input, "Host")[0].set_value(LLAMA_SERVER).run()
    assert not at.sidebar.warning


def test_sidebar_blocked_address_makes_no_call(monkeypatch):
    at, calls = _sidebar(monkeypatch, [{"models": NOMI, "kind": "openai", "error": ""}])
    _widget(at.sidebar.text_input, "Host")[0].set_value("http://169.254.169.254/v1").run()
    _refresh(at)
    assert calls == []
    assert any("bloccata per sicurezza" in e.value for e in at.sidebar.error)


# --- i nomi con «/» e «:» -----------------------------------------------------------

def test_names_with_slash_and_colon_never_become_file_names(monkeypatch, tmp_path):
    from core import persistence
    from core.conversation import conversation_models
    from export.exporters import create_batch_export_zip, export_to_json, export_to_markdown

    monkeypatch.setattr(persistence, "CONVERSATIONS_DIR", tmp_path)
    nome = NOMI[1]
    messages = [
        {"role": "user", "content": "Ciao", "timestamp": "2026-12-09T10:00:00"},
        {"role": "assistant", "content": "Eccomi", "timestamp": "2026-12-09T10:00:05",
         "model": nome, "provider": "Remote host"},
    ]
    assert persistence.save_conversation("20261209_100000", "2026-12-09T10:00:00", messages,
                                         nome, "Remote host", 12)
    # un file solo, con il nome dell'id: nessuna cartella «unsloth» nata dal «/»
    assert [p.name for p in tmp_path.rglob("*")] == ["conv_20261209_100000.json"]
    loaded = persistence.load_conversation("20261209_100000")
    assert loaded["model"] == nome
    assert conversation_models(loaded["messages"], "", "")["model"] == nome

    meta = {"model": nome, "provider": "Remote host", "conversation_id": "20261209_100000"}
    assert f"**Modello:** {nome}" in export_to_markdown(messages, meta)
    assert json.loads(export_to_json(messages, meta))["conversation"]["model"] == nome

    data = create_batch_export_zip([{"id": "20261209_100000"}], "Markdown")
    names = zipfile.ZipFile(BytesIO(data)).namelist()
    assert len(names) == 1 and "unsloth" not in names[0] and ":" not in names[0]


# --- intorno: la destinazione e le immagini -----------------------------------------

def test_llama_server_on_the_lan_is_in_house_like_ollama():
    llama = classify_destination("Remote host", "", LLAMA_SERVER)
    ollama = classify_destination("Remote host", "", OLLAMA)
    assert llama["outside"] is False and llama["category"] == "private"
    assert (llama["outside"], llama["category"], llama["host"]) == (
        ollama["outside"], ollama["category"], ollama["host"])


def test_llama_server_on_the_lan_is_not_blocked():
    from core.url_validator import is_blocked

    assert is_blocked(LLAMA_SERVER) == (False, "")


@pytest.mark.parametrize("nome", NOMI)
def test_vision_is_not_recognised_by_these_names(nome):
    """Limite dichiarato della 1.20.0: l'app riconosce i modelli vision dal nome
    (llava, moondream, …). I tre della Precision accettano le immagini, ma dal
    nome non si vede: le immagini allegate vengono ignorate, con l'avviso.
    Se un giorno si decide dal campo «input_modalities» di /v1/models, questo
    test va cambiato insieme al CHANGELOG."""
    assert is_vision_model(nome) is False
