# tests/test_vision_from_server.py
# DeepAiUG v1.21.0 (giro 19) — due cose:
#   A. la riga accanto ai pallini quando la prima risposta tarda (Local e
#      Remote host, non il cloud);
#   B. se un modello accetta le immagini lo dice il server: /v1/models
#      (architecture.input_modalities) per un server compatibile con OpenAI,
#      POST /api/show (capabilities) per Ollama. Quando il server non lo dice
#      resta l'elenco dei nomi (VISION_MODEL_PATTERNS).
# Server FINTO (tests/fakes_http.py), nessuna rete.
# ============================================================================

import pytest
import requests
from streamlit.testing.v1 import AppTest

import core
from core.file_processors import ProcessedFile
from core.llm_client import fetch_model_vision, fetch_remote_models
from tests.fakes_http import FakeResponse, FakeSession, connection_refused
from ui.chat import LOADING_HINT_TEXT, typing_indicator_html
from ui.file_upload import is_vision_model, no_vision_warning
from ui.styles import MAIN_CSS

OLLAMA = "http://192.168.1.21:11434/v1"
OLLAMA_DGX = "http://192.168.1.227:11434/v1"
LLAMA_SERVER = "http://192.168.1.21:8080/v1"
LOCAL = "http://localhost:11434/v1"

QWEN = "unsloth/Qwen4-35B-A3B-GGUF:Q4_K_M"
SOLO_TESTO = "unsloth/Solo-Testo-GGUF:Q4_K_M"
SENZA_ARCHITETTURA = "unsloth/Vecchio-GGUF:Q4_K_M"

# La forma vera di /v1/models del llama-server (09/12/2026): «input_modalities»
# sta dentro «architecture», non in cima alla voce.
V1_MODELS = {"object": "list", "data": [
    {"id": QWEN, "object": "model",
     "architecture": {"input_modalities": ["text", "image"], "output_modalities": ["text"]}},
    {"id": SOLO_TESTO, "object": "model",
     "architecture": {"input_modalities": ["text"], "output_modalities": ["text"]}},
    {"id": SENZA_ARCHITETTURA, "object": "model"},
]}

# Le risposte vere di /api/show (DGX e Precision, 09/12/2026), solo il campo che serve
SHOW_VISION = {"capabilities": ["completion", "vision", "tools", "thinking"], "details": {}}
SHOW_NO_VISION = {"capabilities": ["completion", "tools"], "details": {}}


def _paths(session):
    return [(c["method"], c["path"]) for c in session.calls]


# === A. la riga accanto ai pallini ===================================================

@pytest.mark.parametrize("connection_type", ["Local (Ollama)", "Remote host"])
def test_hint_is_in_the_dots_for_local_and_remote(connection_type):
    html = typing_indicator_html(connection_type)
    assert html.count("<span></span>") == 3  # i pallini di sempre
    assert f'<div class="typing-hint">{LOADING_HINT_TEXT}</div>' in html
    assert LOADING_HINT_TEXT == ("Il server potrebbe stare caricando il modello: "
                                 "la prima risposta può chiedere anche un minuto.")


@pytest.mark.parametrize("connection_type", ["Cloud provider", "", "altro"])
def test_no_hint_for_the_cloud(connection_type):
    html = typing_indicator_html(connection_type)
    assert html == '<div class="typing-indicator"><span></span><span></span><span></span></div>'


def test_hint_is_hidden_and_comes_after_ten_seconds():
    """La riga la fa comparire il CSS: nascosta, e l'animazione parte dopo 10 s."""
    rule = MAIN_CSS.split(".typing-hint {", 1)[1].split("}", 1)[0]
    assert "visibility: hidden" in rule and "opacity: 0" in rule
    assert "typing-hint-in" in rule and " 10s " in rule and "forwards" in rule
    assert "@keyframes typing-hint-in" in MAIN_CSS


def test_app_gives_the_connection_type_to_the_dots(monkeypatch, tmp_path):
    """Nell'app i pallini ricevono il tipo di connessione: è lui che decide la riga."""
    import core.llm_client as llm

    monkeypatch.setattr("core.persistence.CONVERSATIONS_DIR", tmp_path)

    class Server:
        def stream_invoke(self, x):
            yield type("C", (), {"text": "Risposta finta"})()

    seen = []
    monkeypatch.setattr(llm, "_create_raw_client", lambda *a, **k: Server())
    monkeypatch.setattr("ui.show_typing_indicator", lambda *a, **k: seen.append((a, k)))
    at = AppTest.from_file("app.py", default_timeout=120)
    at.session_state["connection_type"] = "Remote host"
    at.run()
    [w for w in at.sidebar.text_input if w.label == "Modello"][0].set_value(QWEN).run()
    at.text_area(key="msg_input").set_value("Ciao")
    at.button(key="FormSubmitter:msg_form-🚀 Invia").click().run()
    assert not at.exception, at.exception
    assert seen == [(("Remote host",), {})]


# === B. il server compatibile con OpenAI: dalla stessa risposta dell'elenco ==========

def test_openai_list_says_who_takes_images_without_one_more_request():
    s = FakeSession({("get", "/v1/models"): FakeResponse(200, V1_MODELS)})  # /api/tags → 404
    got = fetch_remote_models(LLAMA_SERVER, session=s)
    assert got["models"] == [QWEN, SOLO_TESTO, SENZA_ARCHITETTURA] and got["kind"] == "openai"
    # sì, no, e chi non lo dichiara non c'è: «non si sa»
    assert got["vision"] == {QWEN: True, SOLO_TESTO: False}
    assert _paths(s) == [("get", "/api/tags"), ("get", "/v1/models")]  # nessuna richiesta in più


@pytest.mark.parametrize("architecture", [
    None, "testo", [], {}, {"input_modalities": "image"}, {"input_modalities": None},
    {"modality": "text+image"},
])
def test_architecture_that_does_not_say_is_unknown(architecture):
    body = {"data": [{"id": QWEN, "architecture": architecture}]}
    s = FakeSession({("get", "/v1/models"): FakeResponse(200, body)})
    got = fetch_remote_models(LLAMA_SERVER, session=s)
    assert got["models"] == [QWEN] and got["vision"] == {}


def test_ollama_list_says_nothing_about_images():
    s = FakeSession({("get", "/api/tags"): FakeResponse(200, {"models": [{"name": "llava:7b"}]})})
    got = fetch_remote_models(OLLAMA, session=s)
    assert got["vision"] == {} and _paths(s) == [("get", "/api/tags")]


def test_no_list_no_vision():
    got = fetch_remote_models(OLLAMA, session=FakeSession({("get", "/api/tags"): connection_refused()}))
    assert got["models"] == [] and got["vision"] == {}


# === B. Ollama: POST /api/show, una richiesta per il modello scelto ===================

def test_ollama_with_vision():
    s = FakeSession({("post", "/api/show"): FakeResponse(200, SHOW_VISION)})
    assert fetch_model_vision(OLLAMA_DGX, "qwen4:35b-a3b", session=s) is True
    assert _paths(s) == [("post", "/api/show")]
    assert s.calls[0]["json"] == {"model": "qwen4:35b-a3b"}
    assert s.calls[0]["timeout"] == 5
    assert "headers" not in s.calls[0]  # senza chiave, nessuna intestazione in più


def test_ollama_without_vision():
    s = FakeSession({("post", "/api/show"): FakeResponse(200, SHOW_NO_VISION)})
    assert fetch_model_vision(OLLAMA, "llama3.2:latest", session=s) is False


@pytest.mark.parametrize("answer", [
    FakeResponse(404, {"error": "model 'x' not found"}),     # il modello non c'è, o non è Ollama
    FakeResponse(500, {"error": "boom"}),
    FakeResponse(401, {"error": "unauthorized"}),
    FakeResponse(200, raw="<html>"),                          # non è JSON
    FakeResponse(200, {"details": {}}),                       # un Ollama vecchio: niente «capabilities»
    FakeResponse(200, {"capabilities": "vision"}),            # non è un elenco
    FakeResponse(200, ["vision"]),
    connection_refused(),                                     # server spento
    requests.Timeout("read timed out"),                       # non risponde
])
def test_api_show_that_does_not_say_is_unknown(answer):
    s = FakeSession({("post", "/api/show"): answer})
    assert fetch_model_vision(OLLAMA, "llava:7b", session=s) is None
    assert _paths(s) == [("post", "/api/show")]  # una richiesta, non si riprova


def test_no_model_no_request():
    s = FakeSession({("post", "/api/show"): FakeResponse(200, SHOW_VISION)})
    assert fetch_model_vision(OLLAMA, "", session=s) is None and s.calls == []


def test_key_is_sent_to_api_show_as_bearer():
    s = FakeSession({("post", "/api/show"): FakeResponse(200, SHOW_VISION)})
    assert fetch_model_vision(OLLAMA, "qwen4:35b-a3b", api_key="segreta", session=s) is True
    assert s.calls[0]["headers"] == {"Authorization": "Bearer segreta"}


def test_blocked_address_makes_no_request():
    s = FakeSession({("post", "/api/show"): FakeResponse(200, SHOW_VISION)})
    assert fetch_model_vision("http://169.254.169.254/v1", "llava", session=s) is None
    assert s.calls == []


@pytest.mark.parametrize("base_url", [OLLAMA, OLLAMA.rstrip("/v1"), OLLAMA + "/"])
def test_api_show_address_with_or_without_v1(base_url):
    seen = []

    class Recorder(FakeSession):
        def post(self, url, **kwargs):
            seen.append(url)
            return super().post(url, **kwargs)

    fetch_model_vision(base_url, "x", session=Recorder({("post", "/api/show"): FakeResponse(200, SHOW_VISION)}))
    assert seen == ["http://192.168.1.21:11434/api/show"]


# === B. il verdetto nella sessione: server, nomi, memoria ============================

class Show:
    """/api/show finto: {(base_url, modello): True | False | None}; conta le richieste."""

    def __init__(self, answers):
        self.answers = answers
        self.calls = []

    def __call__(self, base_url, model, api_key="", timeout=5, session=None):
        self.calls.append({"base_url": base_url, "model": model, "api_key": api_key})
        return self.answers.get((base_url, model))


def _verdict_app(monkeypatch, show, lists=None, connection_type="Remote host", local_models=None):
    """La sidebar vera più images_verdict, come fa app.py a ogni ridisegno."""
    monkeypatch.setattr("ui.file_upload.fetch_model_vision", show)
    monkeypatch.setattr("config.settings.load_remote_servers_config", lambda *a, **k: None)
    monkeypatch.setattr("ui.sidebar.llm_config.get_local_ollama_models",
                        lambda *a, **k: list(local_models or []))
    listed = []

    def fake_fetch(base_url, api_key="", timeout=10, session=None):
        listed.append(base_url)
        return (lists or {})[base_url]

    monkeypatch.setattr(core, "fetch_remote_models", fake_fetch)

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
    return at, listed


def _field(at, label):
    return [w for w in at.sidebar.text_input if w.label == label][0]


def _model_menu(at):
    return [w for w in at.sidebar.selectbox if w.label == "Modello"][0]


def _host(at, url):
    _field(at, "Host").set_value(url).run()
    assert not at.exception, at.exception


def _refresh(at, label="Aggiorna modelli"):
    [b for b in at.sidebar.button if b.label.endswith(label)][0].click().run()
    assert not at.exception, at.exception


def _ollama_list(*names):
    return {"models": list(names), "kind": "ollama", "error": "", "vision": {}}


OPENAI_LIST = {"models": [QWEN, SOLO_TESTO, SENZA_ARCHITETTURA, "llava-senza-architettura"],
               "kind": "openai", "error": "", "vision": {QWEN: True, SOLO_TESTO: False}}


def test_openai_server_decides_from_its_list_and_asks_nothing_more(monkeypatch):
    show = Show({})
    at, listed = _verdict_app(monkeypatch, show, {LLAMA_SERVER: OPENAI_LIST})
    _host(at, LLAMA_SERVER)
    _refresh(at)
    # un nome che l'elenco dei nomi non conosce: lo dice il server
    assert is_vision_model(QWEN) is False
    assert at.session_state["_out"]["model"] == QWEN
    assert at.session_state["_verdict"] == (True, "server")
    _model_menu(at).set_value(SOLO_TESTO).run()
    assert at.session_state["_verdict"] == (False, "server")
    # una voce senza «architecture»: non si sa, vale il nome
    _model_menu(at).set_value(SENZA_ARCHITETTURA).run()
    assert at.session_state["_verdict"] == (False, "names")
    _model_menu(at).set_value("llava-senza-architettura").run()
    assert at.session_state["_verdict"] == (True, "names")
    assert show.calls == []  # a un server che non è Ollama /api/show non si chiede
    assert listed == [LLAMA_SERVER]


def test_ollama_is_asked_once_for_the_chosen_model_only(monkeypatch):
    show = Show({(OLLAMA_DGX, "qwen4:35b-a3b"): True, (OLLAMA_DGX, "llama3.2:latest"): False})
    at, _ = _verdict_app(monkeypatch, show, {
        OLLAMA_DGX: _ollama_list("qwen4:35b-a3b", "llama3.2:latest", "gpt-oss:120b")})
    _host(at, OLLAMA_DGX)
    _refresh(at)
    assert at.session_state["_verdict"] == (True, "server")
    assert [c["model"] for c in show.calls if c["base_url"] == OLLAMA_DGX] == ["qwen4:35b-a3b"]
    before = len(show.calls)
    at.run()
    at.run()  # due ridisegni: nessuna richiesta in più
    assert len(show.calls) == before
    _model_menu(at).set_value("llama3.2:latest").run()
    assert at.session_state["_verdict"] == (False, "server")
    assert len(show.calls) == before + 1  # una per il modello nuovo, non per tutto l'elenco
    _model_menu(at).set_value("qwen4:35b-a3b").run()
    assert at.session_state["_verdict"] == (True, "server")
    assert len(show.calls) == before + 1  # già ricordata


def test_server_wins_against_the_name(monkeypatch):
    """Un nome dell'elenco (llava) a cui il server dice no, e viceversa."""
    show = Show({(OLLAMA, "llava:7b"): False, (OLLAMA, "gemma4:26b-a4b"): True})
    at, _ = _verdict_app(monkeypatch, show, {OLLAMA: _ollama_list("llava:7b", "gemma4:26b-a4b")})
    _host(at, OLLAMA)
    _refresh(at)
    assert is_vision_model("llava:7b") is True
    assert at.session_state["_verdict"] == (False, "server")
    _model_menu(at).set_value("gemma4:26b-a4b").run()
    assert is_vision_model("gemma4:26b-a4b") is False
    assert at.session_state["_verdict"] == (True, "server")


def test_when_api_show_does_not_say_the_names_decide(monkeypatch):
    show = Show({})  # None per tutti: errore, server spento, risposta che non si legge
    at, _ = _verdict_app(monkeypatch, show, {OLLAMA: _ollama_list("llava:7b", "llama3.2:latest")})
    _host(at, OLLAMA)
    _refresh(at)
    assert at.session_state["_verdict"] == (True, "names")
    _model_menu(at).set_value("llama3.2:latest").run()
    assert at.session_state["_verdict"] == (False, "names")
    n = len(show.calls)
    at.run()
    assert len(show.calls) == n  # anche «non si sa» si ricorda: non si richiede a ogni ridisegno


def test_refresh_models_asks_again(monkeypatch):
    show = Show({})
    at, _ = _verdict_app(monkeypatch, show, {OLLAMA: _ollama_list("gemma4:26b-a4b")})
    _host(at, OLLAMA)
    _refresh(at)
    assert at.session_state["_verdict"] == (False, "names")  # il server era muto
    asked = [c for c in show.calls if c["base_url"] == OLLAMA]
    assert len(asked) == 1
    show.answers[(OLLAMA, "gemma4:26b-a4b")] = True  # ora risponde
    at.run()
    assert at.session_state["_verdict"] == (False, "names")  # senza «Aggiorna» resta quella di prima
    _refresh(at)
    assert at.session_state["_verdict"] == (True, "server")
    assert len([c for c in show.calls if c["base_url"] == OLLAMA]) == 2


def test_changing_server_does_not_keep_the_answer_of_the_other(monkeypatch):
    """Lo stesso nome su due server, con due risposte: vale quella del server scelto."""
    show = Show({(OLLAMA, "gemma4:26b-a4b"): False, (OLLAMA_DGX, "gemma4:26b-a4b"): True})
    lists = {OLLAMA: _ollama_list("gemma4:26b-a4b"), OLLAMA_DGX: _ollama_list("gemma4:26b-a4b")}
    at, _ = _verdict_app(monkeypatch, show, lists)
    _host(at, OLLAMA)
    _refresh(at)
    assert at.session_state["_verdict"] == (False, "server")
    _host(at, OLLAMA_DGX)
    _refresh(at)
    assert at.session_state["_out"] == {"model": "gemma4:26b-a4b", "base_url": OLLAMA_DGX}
    assert at.session_state["_verdict"] == (True, "server")
    _host(at, OLLAMA)  # tornando: la sua, senza richiederla
    n = len(show.calls)
    at.run()
    assert at.session_state["_verdict"] == (False, "server") and len(show.calls) == n


def test_openai_answer_does_not_follow_to_another_server(monkeypatch):
    """QWEN «sì» sul llama-server; lo stesso nome scritto a mano su un Ollama che non lo dice."""
    show = Show({})
    at, _ = _verdict_app(monkeypatch, show, {LLAMA_SERVER: OPENAI_LIST})
    _host(at, LLAMA_SERVER)
    _refresh(at)
    assert at.session_state["_verdict"] == (True, "server")
    _host(at, OLLAMA)
    _field(at, "Modello").set_value(QWEN).run()
    assert at.session_state["_out"] == {"model": QWEN, "base_url": OLLAMA}
    assert at.session_state["_verdict"] == (False, "names")
    assert [c["base_url"] for c in show.calls if c["model"] == QWEN] == [OLLAMA]


def test_typed_model_on_a_server_never_asked_gets_one_api_show(monkeypatch):
    show = Show({(OLLAMA_DGX, "qwen4:35b-a3b"): True})
    at, listed = _verdict_app(monkeypatch, show)
    _host(at, OLLAMA_DGX)
    _field(at, "Modello").set_value("qwen4:35b-a3b").run()
    at.run()
    assert at.session_state["_verdict"] == (True, "server")
    assert [c for c in show.calls if c["model"]] == [
        {"base_url": OLLAMA_DGX, "model": "qwen4:35b-a3b", "api_key": ""}]
    assert listed == []  # l'elenco non si chiede da solo


def test_the_key_goes_with_the_question(monkeypatch):
    show = Show({(OLLAMA, "gemma4:26b-a4b"): True})
    at, _ = _verdict_app(monkeypatch, show)
    _host(at, OLLAMA)
    _field(at, "API Key (opzionale)").set_value("segreta").run()
    _field(at, "Modello").set_value("gemma4:26b-a4b").run()
    assert at.session_state["_verdict"] == (True, "server")
    assert show.calls[-1] == {"base_url": OLLAMA, "model": "gemma4:26b-a4b", "api_key": "segreta"}


def test_local_ollama_is_asked_too_and_refresh_asks_again(monkeypatch):
    show = Show({(LOCAL, "gemma3:4b"): True})
    at, _ = _verdict_app(monkeypatch, show, connection_type="Local (Ollama)",
                         local_models=["gemma3:4b", "llama3.2:latest"])
    assert at.session_state["_out"] == {"model": "gemma3:4b", "base_url": LOCAL}
    assert at.session_state["_verdict"] == (True, "server")
    at.run()
    assert len(show.calls) == 1
    _model_menu(at).set_value("llama3.2:latest").run()
    assert at.session_state["_verdict"] == (False, "names")  # il finto non lo conosce: non si sa
    assert len(show.calls) == 2
    _refresh(at, "Aggiorna")
    assert len(show.calls) == 3  # «🔄 Aggiorna» butta le risposte: si richiede per il modello scelto


# === B. il cloud non cambia ==========================================================

def test_cloud_is_never_asked(monkeypatch):
    """A una destinazione cloud non si chiede niente; e le immagini non partono comunque."""
    show = Show({("https://api.openai.com/v1", "gpt-4o"): True})
    monkeypatch.setattr("ui.file_upload.fetch_model_vision", show)

    def script():
        import streamlit as st

        from ui.file_upload import images_verdict, render_file_upload_widget

        st.session_state["_cloud"] = [
            images_verdict("Cloud provider", "gpt-4o", "https://api.openai.com/v1", "sk-x"),
            images_verdict("Cloud provider", "llava", "https://api.openai.com/v1", "sk-x"),
        ]
        st.session_state["_widget"] = render_file_upload_widget(
            "Remote host", "gpt-4o", outside=True, base_url="https://203.0.113.5/v1")

    at = AppTest.from_function(script, default_timeout=30)
    at.run()
    assert not at.exception, at.exception
    # per il cloud decide il nome, come prima della 1.21.0
    assert at.session_state["_cloud"] == [(False, "names"), (True, "names")]
    # fuori casa il widget non accetta file: nessuna immagine, qualunque cosa dica il server
    files, has_images, _ = at.session_state["_widget"]
    assert files == [] and has_images is False
    assert "Upload file disabilitato per privacy" in at.warning[0].value
    assert show.calls == []


def test_app_never_sends_images_outside_even_if_the_server_says_yes(monkeypatch, tmp_path):
    """L'app intera, Remote host su un indirizzo pubblico, con un'immagine rimasta in
    attesa nella sessione e un server che direbbe «sì»: parte solo il testo."""
    import core.llm_client as llm

    monkeypatch.setattr("core.persistence.CONVERSATIONS_DIR", tmp_path)
    monkeypatch.setattr("config.settings.load_remote_servers_config", lambda *a, **k: None)
    sent = []

    class Server:
        def invoke(self, x):
            return type("R", (), {"text": "ok"})()

        def stream_invoke(self, x):
            sent.append(x)
            yield type("C", (), {"text": "Risposta finta"})()

    show = Show({("http://8.8.8.8:11434/v1", "llava:7b"): True})
    monkeypatch.setattr("ui.file_upload.fetch_model_vision", show)
    monkeypatch.setattr(llm, "_create_raw_client", lambda *a, **k: Server())
    image = ProcessedFile("foto.png", "image", "QUJD", "image/png", 3)
    # anche se un'immagine fosse rimasta in attesa (il widget fuori casa non ne lascia)
    monkeypatch.setattr("ui.file_upload.get_pending_files", lambda: ([image], True, None))
    at = AppTest.from_file("app.py", default_timeout=120)
    at.session_state["connection_type"] = "Remote host"
    at.run()
    _host(at, "http://8.8.8.8:11434/v1")
    _field(at, "Modello").set_value("llava:7b").run()
    at.text_area(key="msg_input").set_value("Che cosa vedi?")
    at.button(key="FormSubmitter:msg_form-🚀 Invia").click().run()
    assert not at.exception, at.exception
    assert len(sent) == 1 and isinstance(sent[0], str)  # solo testo: nessun MediaBlock
    assert show.calls == []


# === B. il widget e l'avviso, nei tre casi ===========================================

def _widget_app(monkeypatch, show, model, base_url=OLLAMA):
    monkeypatch.setattr("ui.file_upload.fetch_model_vision", show)
    image = ProcessedFile("foto.png", "image", "QUJD", "image/png", 3)
    monkeypatch.setattr("streamlit.file_uploader", lambda *a, **k: ["foto.png"])
    monkeypatch.setattr("ui.file_upload.process_multiple_files", lambda files: [image])
    monkeypatch.setattr("ui.file_upload.render_file_preview", lambda *a, **k: None)

    def script(model, base_url):
        import streamlit as st

        from ui.file_upload import render_file_upload_widget

        st.session_state["_widget"] = render_file_upload_widget(
            "Remote host", model, outside=False, base_url=base_url)

    at = AppTest.from_function(script, default_timeout=30, kwargs={"model": model, "base_url": base_url})
    at.run()
    assert not at.exception, at.exception
    return at


def test_widget_yes_keeps_the_image_and_says_nothing(monkeypatch):
    at = _widget_app(monkeypatch, Show({(OLLAMA, "gemma4:26b-a4b"): True}), "gemma4:26b-a4b")
    files, has_images, warning = at.session_state["_widget"]
    assert [f.filename for f in files] == ["foto.png"] and has_images is True and warning is None
    assert not at.warning


def test_widget_no_from_the_server_drops_the_image_and_says_who_said_it(monkeypatch):
    at = _widget_app(monkeypatch, Show({(OLLAMA, "llava:7b"): False}), "llava:7b")
    files, has_images, warning = at.session_state["_widget"]
    assert files == [] and has_images is False
    assert warning == "Immagini ignorate - llava:7b non supporta Vision"
    text = at.warning[0].value
    assert "**Immagini rilevate** ma il modello `llava:7b` non supporta Vision" in text
    assert "lo dice il server" in text and "**ignorate**" in text


def test_widget_unknown_drops_the_image_and_says_the_server_did_not_say(monkeypatch):
    at = _widget_app(monkeypatch, Show({}), "llama3.2:latest")
    files, has_images, _ = at.session_state["_widget"]
    assert files == [] and has_images is False
    text = at.warning[0].value
    assert "**Immagini rilevate**" in text and "`llama3.2:latest`" in text
    assert "il server non lo dice" in text and "Aggiorna" in text and "**ignorate**" in text
    assert "lo dice il server" not in text


def test_widget_unknown_with_a_known_name_keeps_the_image(monkeypatch):
    at = _widget_app(monkeypatch, Show({}), "llava:7b")
    _, has_images, _ = at.session_state["_widget"]
    assert has_images is True and not at.warning


def test_widget_without_images_asks_nothing(monkeypatch):
    show = Show({})
    monkeypatch.setattr("ui.file_upload.fetch_model_vision", show)
    monkeypatch.setattr("streamlit.file_uploader", lambda *a, **k: [])

    def script():
        from ui.file_upload import render_file_upload_widget

        render_file_upload_widget("Remote host", "llava:7b", outside=False,
                                  base_url="http://192.168.1.21:11434/v1")

    at = AppTest.from_function(script, default_timeout=30)
    at.run()
    assert not at.exception, at.exception
    assert show.calls == []  # senza immagini la domanda al server non parte


def test_the_two_warnings_are_different():
    assert no_vision_warning("m", "server") != no_vision_warning("m", "names")
