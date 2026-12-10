# tests/conftest.py
# DeepAiUG v1.15.4 — Configurazione comune dei test
# ============================================================================
# I test girano sempre sul processore: sui portatili con GPU non supportate
# dalla build di torch installata (es. MX250) gli embedding falliscono con
# "CUDA error: no kernel image is available", e l'esito dei test non deve
# dipendere dalla scheda video. Va impostato prima di importare torch.
# ============================================================================

import os
import sys
from pathlib import Path

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")

# La radice del repo nel path, così "import core..." funziona da qualsiasi cartella
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pytest


# v1.18.0+ — I file aperti. Ogni ChromaDB aperto tiene una decina di file
# (chroma.sqlite3, i quattro .bin di ogni indice, un socket) e ChromaDB non li
# lascia finché il suo «sistema» non viene fermato: li tiene in un registro
# della classe, uno per cartella. L'app apre sempre le stesse due cartelle; i
# test ne aprono una nuova ciascuno, e a fine suite i file aperti erano più di
# duemila: con il limite di serie di Linux (ulimit -n 1024) la suite cadeva a
# metà con «OSError: [Errno 24] Too many open files».
# Sopra questa soglia la suite fallisce con un messaggio chiaro (vedi in fondo).
SOGLIA_FILE_APERTI = 256

_file_aperti_massimo = {"numero": 0, "test": ""}


def _file_aperti():
    """Quanti file ha aperti il processo dei test (None dove /proc non c'è)."""
    try:
        return len(os.listdir("/proc/self/fd"))
    except OSError:
        return None


@pytest.fixture(autouse=True)
def _chiude_i_chromadb_del_test(request):
    """
    Alla fine di ogni test ferma i ChromaDB che il test ha aperto, così i loro
    file si chiudono subito e non alla fine della suite. Quelli che c'erano
    già prima del test non si toccano.
    """
    try:
        from chromadb.api.shared_system_client import SharedSystemClient
    except ImportError:
        yield
        return

    prima = set(SharedSystemClient._identifier_to_system)
    yield
    for cartella in list(SharedSystemClient._identifier_to_system):
        if cartella in prima:
            continue
        sistema = SharedSystemClient._identifier_to_system.pop(cartella)
        try:
            sistema.stop()
        except Exception:
            pass

    aperti = _file_aperti()
    if aperti is not None and aperti > _file_aperti_massimo["numero"]:
        _file_aperti_massimo["numero"] = aperti
        _file_aperti_massimo["test"] = request.node.nodeid


@pytest.fixture(autouse=True)
def _kb_in_cartelle_temporanee(monkeypatch, tmp_path_factory):
    """
    v1.16.3 — Nessun test apre knowledge_base/vectorstore della repo: l'indice
    della Knowledge Base di ogni test sta in una cartella temporanea sua.
    (Un KnowledgeBaseManager() senza percorso, come quello di app.py, finiva
    sull'indice vero.)

    Lo stesso per la KB Chat (knowledge_base/chat_kb_vectorstore e
    chat_kb_meta.json): un test che non li sposta da sé finiva su quelli veri.
    """
    cartella = tmp_path_factory.mktemp("kb_documentale")
    monkeypatch.setattr("rag.vector_store.KNOWLEDGE_BASE_DIR", cartella)
    monkeypatch.setattr(
        "core.kb_chat_indexer.CHAT_KB_PERSIST_PATH", str(cartella / "chat_kb_vectorstore")
    )
    monkeypatch.setattr(
        "core.kb_chat_indexer.CHAT_KB_META_FILE", cartella / "chat_kb_meta.json"
    )


@pytest.fixture(autouse=True)
def _i_modelli_senza_rete(monkeypatch):
    """
    v1.22.0 — Nessun test parla con un server vero per l'elenco di «Local»,
    per lo stato della memoria o per lo sgancio. Dalla 1.22.0 la sidebar
    chiede l'elenco di «Local» via HTTP a localhost e, con «Aggiorna modelli»,
    lo stato al server scelto: senza questo, un test che preme il pulsante
    scriverebbe a un indirizzo vero della rete di casa.

    Di serie: l'elenco di «Local» viene dal ripiego solo se il test l'ha
    sostituito con uno finto (altrimenti è vuoto: nei test «ollama list» non
    parte), lo stato è «il server non lo dice», lo sgancio non parte.
    I test di tests/test_loaded_models.py mettono al loro posto un server finto.
    """
    from core.llm_client import get_local_ollama_models as comando_vero

    def elenco_locale(base_url, timeout=5, session=None, fallback=None):
        finto = fallback if fallback is not None and fallback is not comando_vero else None
        return {"models": list(finto()) if finto else [], "kind": "",
                "vision": {}, "source": "ollama list"}

    monkeypatch.setattr("ui.sidebar.llm_config.fetch_local_models", elenco_locale)
    monkeypatch.setattr(
        "ui.sidebar.loaded_models.fetch_loaded_models",
        lambda *a, **k: {"known": False, "kind": "", "models": [], "error": ""},
    )
    monkeypatch.setattr(
        "ui.sidebar.loaded_models.unload_model",
        lambda *a, **k: {"ok": False, "error": "nei test lo sgancio non parte"},
    )
    # dopo uno sgancio la sidebar può aspettare prima di rileggere lo stato
    monkeypatch.setattr("ui.sidebar.loaded_models._pause", lambda seconds: None)


def _troppi_file_aperti():
    return _file_aperti_massimo["numero"] > SOGLIA_FILE_APERTI


def pytest_sessionfinish(session, exitstatus):
    """
    La protezione: se durante la suite i file aperti hanno superato la soglia,
    la suite fallisce anche con tutti i test verdi. Di solito vuol dire che un
    test apre qualcosa (un ChromaDB, un file, un socket) e non lo chiude.
    """
    if _troppi_file_aperti() and session.exitstatus == 0:
        session.exitstatus = 1


def pytest_terminal_summary(terminalreporter):
    """Il perché, scritto in fondo dove si legge."""
    if not _troppi_file_aperti():
        return
    terminalreporter.write_sep("=", "TROPPI FILE APERTI", red=True, bold=True)
    terminalreporter.write_line(
        f"{_file_aperti_massimo['numero']} file aperti dopo "
        f"{_file_aperti_massimo['test']} (soglia {SOGLIA_FILE_APERTI}, in "
        "tests/conftest.py)."
    )
    terminalreporter.write_line(
        "Con il limite di serie di Linux (ulimit -n 1024) la suite cadrebbe con "
        "«Too many open files»: cerca il test che apre un ChromaDB, un file o "
        "un socket e non lo chiude."
    )
