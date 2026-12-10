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
    assert got == {"models": ["gpt-oss:20b", "llama3.2:latest"], "kind": "ollama", "error": "",
                   "vision": {}, "chat": {}}  # v1.21.0: Ollama nell'elenco non dice chi accetta le immagini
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
    # v1.21.0: «vision» è vuoto perché queste voci non hanno «architecture»
    assert got == {"models": NOMI, "kind": "openai", "error": "", "vision": {}, "chat": {}}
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
def test_vision_for_these_names_comes_from_the_server_not_from_the_name(nome):
    """Nella 1.20.0 questo test fissava un limite: i tre della Precision
    accettano le immagini, ma dal nome non si vede, e l'app le ignorava.
    Dalla 1.21.0 il nome resta non riconosciuto (l'elenco dei nomi non è
    cambiato), ma lo dice il server: /v1/models dà «architecture.input_modalities»
    e l'elenco torna con «vision». Il resto è in tests/test_vision_from_server.py."""
    assert is_vision_model(nome) is False
    voce = {"id": nome, "architecture": {"input_modalities": ["text", "image"]}}
    s = FakeSession({("get", "/v1/models"): FakeResponse(200, {"data": [voce]})})
    assert fetch_remote_models(LLAMA_SERVER, session=s)["vision"] == {nome: True}


# --- il seguito: le voci dei server e il menu che segue il server scelto -------------

PRECISION_OLLAMA = "http://192.168.1.21:11434/v1"
PRECISION_UNSLOTH = "http://192.168.1.21:8080/v1"
DGX_OLLAMA = "http://192.168.1.227:11434/v1"
DGX_UNSLOTH = "http://192.168.1.227:8080/v1"
DOPEY = "http://192.168.1.151:11434/v1"

VOCI = {
    "🚀 Ollama · P6000": PRECISION_OLLAMA,
    "🦙 Unsloth · P6000": PRECISION_UNSLOTH,
    "🧠 Ollama · DGX": DGX_OLLAMA,
    "🦙 Unsloth · DGX": DGX_UNSLOTH,
    "🤖 Ollama · Dopey": DOPEY,
}
NOMI_DGX = ["qwen4:35b-a3b", "gpt-oss:120b", "gemma4:26b-a4b"]
SPENTO = "Elenco dei modelli non disponibile: 192.168.1.227:8080 non risponde (server spento o indirizzo sbagliato). Scrivi il nome del modello a mano."


def test_repo_file_gives_the_five_servers():
    from config.settings import (
        get_available_remote_servers,
        get_remote_server_mode,
        get_remote_servers_settings,
        load_remote_servers_config,
    )

    config = load_remote_servers_config()
    servers = get_available_remote_servers(config)
    got = {f"{s['icon']} {s['name']}": f"http://{s['host']}:{s['port']}/v1" for s in servers}
    assert got == VOCI
    assert list(got) == list(VOCI)  # nell'ordine del file
    assert all(s["description"] for s in servers)
    assert [s["id"] for s in servers] == [
        "precision_ollama", "precision_unsloth", "dgx_ollama", "dgx_unsloth", "dopey"]
    assert config["default_server"] == "dgx_ollama"
    assert get_remote_server_mode(config) == "custom_allowed"
    assert get_remote_servers_settings(config) == {
        "connection_timeout": 10, "show_refresh_button": True}
    assert not any("proxmox" in s["id"].lower() or "Proxmox" in s["name"] for s in servers)
    for url in got.values():  # tutti in casa, nessuno bloccato
        assert classify_destination("Remote host", "", url)["outside"] is False


def _sidebar_with_servers(monkeypatch, by_url, mode="custom_allowed", refresh_button=True):
    """La sidebar su «Remote host» con il remote_servers.yaml della repo."""
    from config.settings import load_remote_servers_config

    config = dict(load_remote_servers_config())
    config["mode"] = mode
    config["settings"] = {**config.get("settings", {}), "show_refresh_button": refresh_button}
    calls = []

    def fake_fetch(base_url, api_key="", timeout=10, session=None):
        calls.append(base_url)
        return by_url[base_url]

    monkeypatch.setattr(core, "fetch_remote_models", fake_fetch)
    monkeypatch.setattr("config.settings.load_remote_servers_config", lambda *a, **k: config)

    def script():
        import streamlit as st

        from ui.sidebar.llm_config import render_llm_config

        out = render_llm_config()
        st.session_state["_out"] = {"model": out[3], "base_url": out[4]}

    at = AppTest.from_function(script, default_timeout=30)
    at.session_state["connection_type"] = "Remote host"
    at.run()
    assert not at.exception, at.exception
    return at, calls


def _server(at):
    return _widget(at.sidebar.selectbox, "Server")[0]


def _choose_server(at, label):
    server = _server(at)
    # «selectable» ha gli indici come valori, «custom_allowed» le etichette
    server.set_value(label if label in server.options else list(VOCI).index(label)).run()
    assert not at.exception, at.exception


def _hint(at):
    return [c.value for c in at.sidebar.caption if "Aggiorna modelli" in c.value]


OK_DGX = {"models": NOMI_DGX, "kind": "ollama", "error": ""}
OK_UNSLOTH = {"models": NOMI, "kind": "openai", "error": ""}


@pytest.mark.parametrize("mode", ["custom_allowed", "selectable"])
def test_server_menu_starts_from_default_and_asks_nothing(monkeypatch, mode):
    at, calls = _sidebar_with_servers(monkeypatch, {}, mode=mode)
    assert at.session_state["_out"]["base_url"] == DGX_OLLAMA  # default_server
    if mode == "custom_allowed":
        assert _server(at).options == list(VOCI) + ["✏️ Inserisci manualmente..."]
        assert _server(at).value == "🧠 Ollama · DGX"
    assert calls == []  # l'elenco si chiede solo con il pulsante
    assert _hint(at) and not _widget(at.sidebar.selectbox, "Modello")
    assert any("MSI EdgeXpert" in c.value for c in at.sidebar.caption)  # la description


def test_models_menu_follows_the_server(monkeypatch):
    at, calls = _sidebar_with_servers(monkeypatch, {
        DGX_OLLAMA: OK_DGX, PRECISION_UNSLOTH: OK_UNSLOTH})
    _refresh(at)
    menu = _widget(at.sidebar.selectbox, "Modello")[0]
    assert menu.options == NOMI_DGX and not _hint(at)
    menu.set_value("gpt-oss:120b").run()
    assert at.session_state["_out"] == {"model": "gpt-oss:120b", "base_url": DGX_OLLAMA}

    # un altro server: i modelli della DGX non restano, e niente si chiede da solo
    _choose_server(at, "🦙 Unsloth · P6000")
    assert not _widget(at.sidebar.selectbox, "Modello")
    assert not at.sidebar.metric and _hint(at)
    assert at.session_state["_out"]["base_url"] == PRECISION_UNSLOTH
    assert at.session_state["_out"]["model"] not in NOMI_DGX
    assert calls == [DGX_OLLAMA]

    _refresh(at)
    menu = _widget(at.sidebar.selectbox, "Modello")[0]
    assert menu.options == NOMI and [m.value for m in at.sidebar.metric] == ["3"]
    menu.set_value(NOMI[2]).run()
    assert at.session_state["_out"]["model"] == NOMI[2]

    # ritorno alla DGX: l'elenco e la scelta di prima, senza un'altra richiesta
    _choose_server(at, "🧠 Ollama · DGX")
    menu = _widget(at.sidebar.selectbox, "Modello")[0]
    assert menu.options == NOMI_DGX and menu.value == "gpt-oss:120b"
    assert at.session_state["_out"] == {"model": "gpt-oss:120b", "base_url": DGX_OLLAMA}

    # e di nuovo alla Precision: Gemma 4, quella scelta lì
    _choose_server(at, "🦙 Unsloth · P6000")
    assert _widget(at.sidebar.selectbox, "Modello")[0].value == NOMI[2]
    assert at.session_state["_out"]["model"] == NOMI[2]
    assert calls == [DGX_OLLAMA, PRECISION_UNSLOTH]


def test_server_off_keeps_its_line_and_the_other_keeps_its_list(monkeypatch):
    at, calls = _sidebar_with_servers(monkeypatch, {
        DGX_OLLAMA: OK_DGX, DGX_UNSLOTH: {"models": [], "kind": "", "error": SPENTO}})
    _refresh(at)
    _choose_server(at, "🦙 Unsloth · DGX")
    assert not at.sidebar.warning  # prima di chiedere non c'è nessun errore
    _refresh(at)
    assert [w.value for w in at.sidebar.warning] == [SPENTO]
    assert not _hint(at) and not _widget(at.sidebar.selectbox, "Modello")
    typed = _widget(at.sidebar.text_input, "Modello")[0]
    assert typed.value == ""  # nessun nome proposto di serie
    typed.set_value("unsloth/gemma-4-26B-A4B-it-GGUF:Q4_K_M").run()

    _choose_server(at, "🧠 Ollama · DGX")  # l'altro ha ancora il suo elenco
    assert not at.sidebar.warning
    assert _widget(at.sidebar.selectbox, "Modello")[0].options == NOMI_DGX
    assert at.session_state["_out"]["model"] == NOMI_DGX[0]

    _choose_server(at, "🦙 Unsloth · DGX")  # la riga e il nome scritto si ritrovano
    assert [w.value for w in at.sidebar.warning] == [SPENTO]
    assert _widget(at.sidebar.text_input, "Modello")[0].value == "unsloth/gemma-4-26B-A4B-it-GGUF:Q4_K_M"
    assert calls == [DGX_OLLAMA, DGX_UNSLOTH]


def test_typed_name_does_not_follow_to_another_server(monkeypatch):
    at, _ = _sidebar_with_servers(monkeypatch, {})
    _widget(at.sidebar.text_input, "Modello")[0].set_value("qwen4:35b-a3b").run()
    assert at.session_state["_out"]["model"] == "qwen4:35b-a3b"
    _choose_server(at, "🤖 Ollama · Dopey")
    assert at.session_state["_out"] == {"model": "", "base_url": DOPEY}
    _choose_server(at, "🧠 Ollama · DGX")
    assert at.session_state["_out"]["model"] == "qwen4:35b-a3b"


def test_manual_host_proposes_an_example_address(monkeypatch):
    at, _ = _sidebar_with_servers(monkeypatch, {})
    _choose_server(at, "✏️ Inserisci manualmente...")
    assert _widget(at.sidebar.text_input, "Host")[0].value == "http://192.168.1.100:11434/v1"


# --- il campo «Modello» scritto a mano parte vuoto ---------------------------------

SUGGERIMENTO = "scrivi qui il nome"


@pytest.mark.parametrize("refresh_button", [True, False])
def test_typed_model_starts_empty_with_a_hint_inside(monkeypatch, refresh_button):
    at, calls = _sidebar_with_servers(monkeypatch, {}, refresh_button=refresh_button)
    _choose_server(at, "🦙 Unsloth · P6000")
    typed = _widget(at.sidebar.text_input, "Modello")[0]
    assert typed.value == "" and typed.placeholder == SUGGERIMENTO
    assert at.session_state["_out"] == {"model": "", "base_url": PRECISION_UNSLOTH}
    assert calls == []


def test_typed_model_is_remembered_without_spaces_around(monkeypatch):
    at, _ = _sidebar_with_servers(monkeypatch, {})
    _choose_server(at, "🦙 Unsloth · P6000")
    _widget(at.sidebar.text_input, "Modello")[0].set_value("  " + NOMI[0] + " ").run()
    assert at.session_state["_out"]["model"] == NOMI[0]
    _choose_server(at, "🤖 Ollama · Dopey")
    assert at.session_state["_out"]["model"] == ""
    _choose_server(at, "🦙 Unsloth · P6000")  # il nome scritto si ritrova
    assert _widget(at.sidebar.text_input, "Modello")[0].value.strip() == NOMI[0]
    assert at.session_state["_out"]["model"] == NOMI[0]


def test_local_field_keeps_its_proposed_name(monkeypatch):
    monkeypatch.setattr("ui.sidebar.llm_config.get_local_ollama_models", lambda *a, **k: [])

    def script():
        from ui.sidebar.llm_config import render_llm_config

        render_llm_config()

    at = AppTest.from_function(script, default_timeout=30)
    at.session_state["connection_type"] = "Local (Ollama)"
    at.run()
    assert not at.exception, at.exception
    assert _widget(at.sidebar.text_input, "Modello")[0].value == "llama3.2"


def _app_on_remote_host(monkeypatch, tmp_path, sent):
    """L'app intera su «Remote host»; il client del modello è finto."""
    import core.llm_client as llm

    monkeypatch.setattr("core.persistence.CONVERSATIONS_DIR", tmp_path)

    class Server:
        def invoke(self, x):
            sent.append(x)
            return type("R", (), {"text": "ok"})()

        def stream_invoke(self, x):
            sent.append(x)
            yield type("C", (), {"text": "Risposta finta"})()

    created = []

    def fake_client(*a, **k):
        created.append((a, k))
        return Server()

    monkeypatch.setattr(llm, "_create_raw_client", fake_client)
    monkeypatch.setattr(core, "fetch_remote_models", lambda *a, **k: pytest.fail("elenco chiesto"))
    at = AppTest.from_file("app.py", default_timeout=120)
    at.session_state["connection_type"] = "Remote host"
    at.run()
    assert not at.exception, at.exception
    return at, created


def _send(at, text):
    at.text_area(key="msg_input").set_value(text)
    at.button(key="FormSubmitter:msg_form-🚀 Invia").click().run()
    assert not at.exception, at.exception


def test_question_without_model_does_not_leave(monkeypatch, tmp_path):
    sent = []
    at, created = _app_on_remote_host(monkeypatch, tmp_path, sent)
    assert _widget(at.sidebar.text_input, "Modello")[0].value == ""
    _send(at, "Quanto fa 2+2?")
    assert sent == [] and created == []  # niente verso il server, nemmeno il client
    assert [e.value for e in at.error] == [
        "❌ Scegli un modello: premi «🔄 Aggiorna modelli» o scrivi il nome."]
    assert at.text_area(key="msg_input").value == "Quanto fa 2+2?"  # la domanda resta
    assert at.session_state["messages"] == []

    # scritto il nome, la stessa domanda parte
    _widget(at.sidebar.text_input, "Modello")[0].set_value(NOMI[0]).run()
    at.button(key="FormSubmitter:msg_form-🚀 Invia").click().run()
    assert not at.exception, at.exception
    assert sent and [m["role"] for m in at.session_state["messages"]] == ["user", "assistant"]
    assert at.session_state["messages"][1]["model"] == NOMI[0]

