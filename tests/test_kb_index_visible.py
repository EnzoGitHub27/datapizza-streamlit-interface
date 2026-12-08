# tests/test_kb_index_visible.py
# DeepAiUG v1.16.3 — giro 11: l'indice della Knowledge Base che si vede.
# ============================================================================
# L'indice ChromaDB restava già su disco fra un avvio e l'altro, ma la
# Interface non lo faceva capire («0 documenti» dopo un riavvio) e lo rifaceva
# senza motivo (aprendo una conversazione salvata). Qui: i dati registrati con
# l'indice, il contatore dopo un «riavvio», l'indice vecchio senza dati,
# l'apertura di una conversazione che non reindicizza, la barra che avanza, i
# valori predefiniti e i limiti dei cursori, il conto dei chunk oltre il
# limite dell'embedder.
# Modello FINTO (vettori a 4 dimensioni), ChromaDB vero in cartelle temporanee
# (tests/conftest.py), documenti inventati, niente rete.
# ============================================================================

import json
from datetime import datetime

import pytest
from streamlit.testing.v1 import AppTest

from rag import embeddings, index_info

# La classe vera, presa prima che i test la sostituiscano con FakeHelper
REAL_HELPER = embeddings._EmbeddingsHelper

# Il modello finto «legge» al massimo questi caratteri (il vero: 512 token)
FAKE_LIMIT = 300


class FakeHelper:
    """Al posto di _EmbeddingsHelper: niente modello vero, niente rete."""

    def __init__(self, model_name):
        self.model_name = model_name
        self.batches = []

    @staticmethod
    def _vec(t):
        return [float(len(t) % 7) + 1.0, float(t.count("a")) + 1.0, 1.0, float(t.count("e")) + 1.0]

    def encode_query(self, texts):
        return [self._vec(t) for t in texts]

    def encode_passages(self, texts):
        self.batches.append(len(texts))
        return [self._vec(t) for t in texts]

    def count_over_limit(self, texts):
        return sum(1 for t in texts if len(t) > FAKE_LIMIT), FAKE_LIMIT


def _restart():
    """Come un riavvio dell'app: i singleton del modello si azzerano."""
    from rag import vector_store

    vector_store._cleaned_paths.clear()  # v1.17.0: le provvisorie si tolgono all'avvio
    embeddings._helper_singleton = None
    embeddings._helper_init_failed = False
    embeddings._embedding_function_singleton = None


@pytest.fixture(autouse=True)
def fake_model(monkeypatch):
    monkeypatch.setattr(embeddings, "_EmbeddingsHelper", FakeHelper)
    _restart()
    yield
    _restart()


def _folder(tmp_path, name="Vault_Finto", notes=3, size=900):
    """Una cartella con `notes` note di circa `size` caratteri."""
    folder = tmp_path / name
    folder.mkdir()
    for i in range(notes):
        body = " ".join(f"parola{i}x{j}" for j in range(size // 10))
        (folder / f"nota_{i}.md").write_text(f"# Nota {i}\n\n{body}\n", encoding="utf-8")
    return folder


def _manager(folder, chunk_size=200, chunk_overlap=50):
    from rag import KnowledgeBaseManager, LocalFolderAdapter, TextChunker

    manager = KnowledgeBaseManager()
    manager.set_chunker(TextChunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap))
    manager.set_adapter(LocalFolderAdapter(
        {"folder_path": str(folder), "extensions": [".md"], "recursive": True}
    ))
    return manager


# ============================================================================
# 1. Che cosa c'è nell'indice, scritto con l'indice · 2. il contatore
# ============================================================================

def test_dopo_un_riavvio_documenti_e_chunk_sono_quelli_giusti(tmp_path):
    from rag import KnowledgeBaseManager

    folder = _folder(tmp_path, notes=3)
    first = _manager(folder, chunk_size=200, chunk_overlap=50)
    assert first.index_documents() is True
    before = first.get_stats()
    assert before["document_count"] == 3 and before["chunk_count"] > 3

    _restart()
    again = KnowledgeBaseManager()  # stesso percorso su disco, memoria vuota
    assert again.documents == [] and again.chunks == []
    stats = again.get_stats()
    assert stats["document_count"] == 3, "dopo un riavvio non deve dire «0 documenti»"
    assert stats["chunk_count"] == before["chunk_count"]
    assert again.is_indexed()

    info = stats["index"]
    assert info["source"] == str(folder.resolve())
    assert info["source_type"] == "local"
    assert (info["chunk_size"], info["chunk_overlap"]) == (200, 50)
    assert info["chunks"] == before["chunk_count"]
    assert datetime.fromisoformat(info["at"]).date() == datetime.now().date()
    assert stats["last_indexed"] == info["at"]
    assert info["seconds"] >= 0


def test_indice_vecchio_senza_dati_documenti_contati_e_resto_non_registrato(tmp_path, monkeypatch):
    from rag import KnowledgeBaseManager
    from rag.models import Chunk, Document
    from rag.vector_store import SimpleVectorStore

    # un indice come lo scriveva la 1.16.2: i chunk e nient'altro
    old = SimpleVectorStore()
    docs = [Document(str(tmp_path / f"nota_{i}.md"), "testo") for i in range(4)]
    chunks = [Chunk(f"pezzo {i} {j}", docs[i], j, 0, 9) for i in range(4) for j in range(3)]
    assert old.add_chunks(chunks) == 12
    assert "index_documents" not in (old.collection.metadata or {})

    _restart()
    manager = KnowledgeBaseManager()
    stats = manager.get_stats()
    assert stats["document_count"] == 4, "i «source» distinti dei chunk"
    assert stats["chunk_count"] == 12
    assert not index_info.is_recorded(stats["index"])
    banner = index_info.banner_text(stats)
    assert "4 documenti | 12 chunks" in banner
    assert banner.count("non registrat") == 3  # sorgente, data, parametri

    # il conto si fa una volta sola: resta scritto con l'indice
    def boom(self):
        raise AssertionError("i metadati dei chunk non si rileggono a ogni giro")

    monkeypatch.setattr(SimpleVectorStore, "_count_legacy_documents", boom)
    assert manager.get_stats()["document_count"] == 4
    _restart()
    assert KnowledgeBaseManager().get_stats()["document_count"] == 4


def test_se_un_indice_si_cancella_o_si_rifa_i_dati_vecchi_non_restano(tmp_path):
    # v1.17.0 — ogni sorgente ha la sua raccolta: i dati dell'indice stanno
    # con lei, e spariscono con lei
    first = _manager(_folder(tmp_path, "Primo", notes=2))
    assert first.index_documents()
    assert index_info.source_name(first.get_stats()["index"]) == "Primo"

    # un'altra sorgente: i dati in uso sono i suoi
    folder = _folder(tmp_path, "Secondo", notes=5)
    second = _manager(folder, chunk_size=400, chunk_overlap=0)
    assert second.index_documents()
    stats = second.get_stats()
    assert index_info.source_name(stats["index"]) == "Secondo"
    assert stats["document_count"] == 5
    assert index_info.format_params(stats["index"]) == "400/0"

    # rifatta con altri valori: restano solo i dati nuovi
    again = _manager(folder, chunk_size=200, chunk_overlap=50)
    assert again.index_documents()
    assert index_info.format_params(again.get_stats()["index"]) == "200/50"
    assert [index_info.entry_name(e) for e in again.list_indexes()].count("Secondo") == 1

    # cancellata: di «Secondo» non resta niente, in uso torna «Primo»
    again.clear()
    stats = again.get_stats()
    assert [index_info.entry_name(e) for e in again.list_indexes()] == ["Primo"]
    assert index_info.source_name(stats["index"]) == "Primo" and stats["document_count"] == 2
    again.clear()
    stats = again.get_stats()
    assert stats["document_count"] == 0 and stats["chunk_count"] == 0 and stats["index"] == {}
    assert again.list_indexes() == [] and again.vector_store.collection is None


def test_un_indice_incompleto_non_si_registra_come_buono(tmp_path, monkeypatch):
    manager = _manager(_folder(tmp_path, notes=6))
    calls = []
    real_begin = manager.vector_store.begin_index

    def flaky_begin(name):
        provisional = real_begin(name)
        real_add = provisional.add

        def flaky_add(**kwargs):
            calls.append(1)
            if len(calls) > 1:
                raise RuntimeError("disco pieno (finto)")
            real_add(**kwargs)

        monkeypatch.setattr(provisional, "add", flaky_add)
        return provisional

    monkeypatch.setattr("rag.vector_store.EMBED_BATCH_SIZE", 8)
    monkeypatch.setattr(manager.vector_store, "begin_index", flaky_begin)
    assert manager.index_documents() is False
    assert len(calls) == 2
    assert not index_info.is_recorded(manager.vector_store.get_index_info())
    assert manager.list_indexes() == [], "niente indice a metà nell'elenco"


# ============================================================================
# I testi: banner, righe prima del pulsante
# ============================================================================

FERROLAGO = {
    "document_count": 80,
    "chunk_count": 229,
    "index": {
        "source": "/home/gilles/Vault/Ferrolago_Brain", "source_type": "local",
        "documents": 80, "chunks": 229, "chunk_size": 2000, "chunk_overlap": 200,
        "at": "2026-12-05T16:38:00", "over_limit": 75, "token_limit": 512, "seconds": 34.0,
    },
}


def test_il_banner_dice_sorgente_documenti_chunk_data_e_parametri():
    text = index_info.banner_text(FERROLAGO, now=datetime(2026, 12, 6))
    assert text == (
        "Ferrolago_Brain · 80 documenti | 229 chunks · indice del 05/12 16:38 · chunk 2000/200"
    )
    # l'anno, se non è quello in corso
    assert "05/12/2026 16:38" in index_info.banner_text(FERROLAGO, now=datetime(2027, 1, 2))
    wiki = {"document_count": 10, "chunk_count": 30, "index": {
        "source": "https://wiki.example.com", "source_type": "mediawiki"}}
    assert index_info.banner_text(wiki).startswith("wiki.example.com · 10 documenti | 30 chunks")


def test_la_riga_prima_del_pulsante():
    # v1.17.0 — la riga «l'indice di X verrà sostituito» non c'è più:
    # indicizzare una sorgente non tocca gli indici delle altre
    entry = {"name": "kb_local_ferrolago-brain_x", "info": FERROLAGO["index"],
             "document_count": 80, "chunk_count": 229}
    key = index_info.source_key("local", "/home/gilles/Vault/Ferrolago_Brain/")
    # la sorgente ha già un indice: verrà rifatto, non se ne fa un doppione
    text = index_info.new_source_note([entry], "local", key, 2000, 200)
    assert "«Ferrolago_Brain» ha già un indice del 05/12: verrà rifatto." in text
    assert "resta finché il nuovo non è completo" in text
    # con i cursori diversi dai valori dell'indice, lo dice
    text = index_info.new_source_note([entry], "local", key, 1200, 200)
    assert "verrà rifatto con chunk 1200/200 (ora è 2000/200)" in text
    # un'altra sorgente: gli altri indici restano
    other = index_info.source_key("local", "/home/gilles/Vault/Altro")
    text = index_info.new_source_note([entry], "local", other, 1200, 200)
    assert "non ha ancora un indice" in text and "gli altri indici restano" in text
    assert "sostituito" not in text
    wiki = index_info.source_key("mediawiki", "https://wiki.example.com", api_path="/w/api.php")
    assert "gli altri indici restano" in index_info.new_source_note([entry], "mediawiki", wiki, 1200, 200)
    # il percorso non è ancora scritto, o non c'è nessun indice: niente da dire
    assert index_info.new_source_note([entry], "local", "", 1200, 200) is None
    assert index_info.new_source_note([], "local", key, 1200, 200) is None
    assert not hasattr(index_info, "index_notes")


def test_chunk_oltre_il_limite_la_riga_solo_se_sono_piu_di_zero():
    assert index_info.over_limit_text(FERROLAGO["index"], 229) == (
        "75 chunk su 229 superano il limite dell'embedder: la loro coda non entra nella ricerca"
    )
    assert index_info.over_limit_text({"over_limit": 0}, 229) is None
    assert index_info.over_limit_text({}, 229) is None


# ============================================================================
# 4. La barra che avanza · 5. la stima dai chunk
# ============================================================================

def test_la_barra_riceve_piu_di_un_aggiornamento_durante_gli_embedding(tmp_path):
    from rag.vector_store import EMBED_BATCH_SIZE

    manager = _manager(_folder(tmp_path, notes=10, size=2000), chunk_size=200, chunk_overlap=50)
    updates, plans = [], []
    assert manager.index_documents(
        progress_callback=lambda status, frac: updates.append((status, frac)),
        plan_callback=lambda docs, chunks, eta: plans.append((docs, chunks, eta)),
    )
    total = manager.get_stats()["chunk_count"]
    assert total > 3 * EMBED_BATCH_SIZE

    embedding = [(s, f) for s, f in updates if "Embedding" in s]
    assert len(embedding) == -(-total // EMBED_BATCH_SIZE) > 3, "un aggiornamento a blocco"
    assert f"{EMBED_BATCH_SIZE}/{total} chunk" in embedding[0][0]
    assert "mancano" in embedding[0][0]
    assert f"{total}/{total} chunk" in embedding[-1][0] and "mancano" not in embedding[-1][0]
    fractions = [f for _, f in updates]
    assert fractions == sorted(fractions) and fractions[-1] == 1.0
    assert all(0 < f < 1 for _, f in embedding[:-1])

    # a blocchi piccoli, dal chunk più lungo al più corto
    helper = embeddings.get_embeddings_helper()
    assert max(helper.batches) == EMBED_BATCH_SIZE and sum(helper.batches) == total

    # la stima: una volta, dopo il taglio, dai chunk
    assert plans == [(10, total, pytest.approx(total * index_info.seconds_per_chunk({}, 200)))]


def test_i_chunk_ordinati_per_lunghezza_restano_tutti_e_con_il_loro_testo(tmp_path):
    manager = _manager(_folder(tmp_path, notes=4, size=1500), chunk_size=200, chunk_overlap=0)
    assert manager.index_documents()
    stored = manager.vector_store.collection.get(include=["documents", "metadatas"])
    by_id = dict(zip(stored["ids"], zip(stored["documents"], stored["metadatas"])))
    assert len(by_id) == len(manager.chunks)
    for chunk in manager.chunks:
        text, meta = by_id[chunk.id]
        assert text == chunk.text and meta["source"] == chunk.document.path


def test_secondi_a_chunk_tarati_sull_ultima_indicizzazione():
    default = index_info.DEFAULT_SECONDS_PER_CHUNK
    # senza misure: il valore di partenza, pieno dal limite dell'embedder in su
    assert index_info.seconds_per_chunk({}, 1600) == pytest.approx(default)
    assert index_info.seconds_per_chunk({}, 2000) == pytest.approx(default)
    assert index_info.seconds_per_chunk({}, 800) == pytest.approx(default / 2)
    # con l'ultima indicizzazione registrata: il tempo misurato su questa macchina
    measured = {"seconds": 114.5, "chunks": 229, "chunk_size": 2000}
    assert index_info.seconds_per_chunk(measured, 2000) == pytest.approx(0.5)
    assert index_info.seconds_per_chunk(measured, 800) == pytest.approx(0.25)
    # troppo pochi chunk per fidarsi
    assert index_info.seconds_per_chunk({"seconds": 9.0, "chunks": 3, "chunk_size": 1200}, 1600) == pytest.approx(default)


def test_il_tempo_che_manca_si_legge():
    assert embeddings.format_remaining(20) == "~20s"
    assert embeddings.format_remaining(200) == "~3 min"
    assert embeddings.format_remaining(4200) == "~1 h 10 min"
    assert embeddings.format_eta(7500) == "~2 h 05 min (operazione lunga)"
    assert embeddings.format_eta(450) == "~7 min (operazione lunga)"


# ============================================================================
# 7. Quanti chunk superano il limite dell'embedder
# ============================================================================

def test_il_conto_dei_chunk_oltre_il_limite_si_registra_con_l_indice(tmp_path):
    # chunk da 400 caratteri contro un limite (finto) di 300: molti sono oltre
    manager = _manager(_folder(tmp_path, notes=3, size=1500), chunk_size=400, chunk_overlap=0)
    assert manager.index_documents()
    info = manager.get_stats()["index"]
    expected = sum(1 for c in manager.chunks if len(c.text) > FAKE_LIMIT)
    assert expected > 0
    assert info["over_limit"] == expected and info["token_limit"] == FAKE_LIMIT
    assert f"{expected} chunk su {len(manager.chunks)} superano" in index_info.over_limit_text(
        info, len(manager.chunks)
    )

    # chunk corti: zero, e la riga non c'è
    short = _manager(_folder(tmp_path, "Corti", notes=2, size=600), chunk_size=200, chunk_overlap=0)
    assert short.index_documents()
    info = short.get_stats()["index"]
    assert info["over_limit"] == 0
    assert index_info.over_limit_text(info, short.get_stats()["chunk_count"]) is None


def test_count_over_limit_del_vero_helper_legge_il_limite_dal_modello():
    real_class = REAL_HELPER  # la classe vera, con un modello finto dentro
    assert real_class is not FakeHelper

    class Tokenizer:
        def __call__(self, texts, truncation, max_length):
            assert truncation is True
            return {"input_ids": [t.split()[:max_length] for t in texts]}

    class Model:
        max_seq_length = 6  # il prefisso «passage:» conta come un token
        tokenizer = Tokenizer()

    helper = object.__new__(real_class)
    helper.model = Model()
    texts = ["uno due tre", "uno due tre quattro cinque", "uno due tre quattro cinque sei", "a b c d e f g h i"]
    assert helper.count_over_limit(texts) == (2, 6)
    assert helper.count_over_limit([]) == (0, 6)


# ============================================================================
# 6. I chunk predefiniti e i limiti dei cursori
# ============================================================================

def test_i_valori_predefiniti_e_i_limiti_dei_cursori():
    import config
    from rag import TextChunker

    assert (config.DEFAULT_CHUNK_SIZE, config.DEFAULT_CHUNK_OVERLAP) == (1200, 200)
    assert (config.CHUNK_SIZE_MIN, config.CHUNK_SIZE_MAX) == (400, 1600)
    assert config.CHUNK_OVERLAP_MAX == 400
    assert config.TOP_K_MAX >= 15 and config.DEFAULT_TOP_K_RESULTS == 5
    chunker = TextChunker()
    assert (chunker.chunk_size, chunker.chunk_overlap) == (1200, 200)


def test_un_valore_fuori_intervallo_si_ferma_al_limite():
    from ui.sidebar.knowledge_base import clamp_to_slider

    assert clamp_to_slider(2000, 400, 1600, 100) == 1600
    assert clamp_to_slider(3000, 400, 1600, 100) == 1600
    assert clamp_to_slider(200, 400, 1600, 100) == 400
    assert clamp_to_slider(1200, 400, 1600, 100) == 1200
    assert clamp_to_slider(1250, 400, 1600, 100) in (1200, 1300)
    assert clamp_to_slider(500, 0, 400, 50) == 400
    assert clamp_to_slider(None, 400, 1600, 100, 1200) == 1200
    assert clamp_to_slider("abc", 1, 15, 1, 5) == 5
    assert clamp_to_slider(20, 1, 15) == 15


# ============================================================================
# Nell'app: riavvio, cursori, apertura di una conversazione
# ============================================================================

def _app(monkeypatch, tmp_path, **session):
    conv_dir = tmp_path / "conversations"
    conv_dir.mkdir(exist_ok=True)
    monkeypatch.setattr("core.persistence.CONVERSATIONS_DIR", conv_dir)
    monkeypatch.setattr("core.kb_chat_indexer.CHAT_KB_PERSIST_PATH", str(tmp_path / "chat_kb_vs"))
    monkeypatch.setattr("core.kb_chat_indexer.CHAT_KB_META_FILE", tmp_path / "chat_kb_meta.json")
    at = AppTest.from_file("app.py", default_timeout=120)
    at.session_state["connection_type"] = "Local (Ollama)"
    at.session_state["models_local"] = ["modello-finto"]
    at.session_state["auto_save_enabled"] = False
    for key, value in session.items():
        at.session_state[key] = value
    at.run()
    assert not at.exception, at.exception
    return at, conv_dir


def _slider(at, label):
    return next(s for s in at.sidebar.slider if s.label == label)


def _sidebar_text(at):
    return "\n".join(
        [e.value for e in at.sidebar.warning] + [e.value for e in at.sidebar.caption]
        + [e.value for e in at.sidebar.success] + [e.value for e in at.sidebar.info]
    )


def test_nell_app_dopo_un_riavvio_il_banner_dice_che_cosa_c_e(monkeypatch, tmp_path):
    folder = _folder(tmp_path, "Vault_Finto", notes=3)
    indexed = _manager(folder)
    assert indexed.index_documents()
    chunk_count = indexed.get_stats()["chunk_count"]
    _restart()

    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    banner = next(s.value for s in at.success if "Knowledge Base ATTIVA" in s.value)
    assert f"Vault_Finto · 3 documenti | {chunk_count} chunks · indice del " in banner
    assert banner.endswith("chunk 200/50")
    side = _sidebar_text(at)
    assert "Sorgente: **Vault_Finto**" in side
    assert "Indice del " in side and "chunk 200/50" in side
    # scelgo «Obsidian Vault» e scrivo un'altra cartella: gli altri indici restano
    source = next(s for s in at.sidebar.selectbox if s.label in ("Seleziona sorgente", "Tipo sorgente"))
    source.set_value(next(o for o in source.options if "Obsidian" in o)).run()
    assert not at.exception, at.exception
    path = next(t for t in at.sidebar.text_input if t.label.startswith("Percorso"))
    path.set_value(str(tmp_path / "Altra_Cartella")).run()
    side = _sidebar_text(at)
    assert "non ha ancora un indice: gli altri indici restano" in side
    assert "verrà sostituito" not in side, "v1.17.0: indicizzare non tocca gli altri indici"
    # la cartella dell'indice: verrà rifatto, e i cursori (1200/200) sono diversi dai suoi valori
    path = next(t for t in at.sidebar.text_input if t.label.startswith("Percorso"))
    path.set_value(str(folder)).run()
    assert not at.exception, at.exception
    side = _sidebar_text(at)
    assert "«Vault_Finto» ha già un indice" in side
    # v1.19.1 — la riga dice perché: i parametri non sono quelli dell'indice che c'è
    assert "verrà rifatto, perché è cambiato: la dimensione dei chunk (era 200, ora 1200); " in side
    assert "la sovrapposizione (era 50, ora 200)" in side and "verrà aggiornato" not in side
    # lo stato del vault ricostruito dai dati dell'indice, senza reindicizzare
    assert at.session_state["vault_file_count"] == 3
    assert at.session_state["vault_last_sync"] > 0


def test_nell_app_valori_salvati_fuori_intervallo_non_danno_errore(monkeypatch, tmp_path):
    folder = _folder(tmp_path, notes=2)
    assert _manager(folder).index_documents()
    _restart()

    at, _ = _app(
        monkeypatch, tmp_path, use_knowledge_base=True,
        kb_chunk_size=2000, kb_chunk_overlap=500, rag_top_k=40,
    )
    assert _slider(at, "Dimensione chunk (caratteri)").value == 1600
    assert _slider(at, "Dimensione chunk (caratteri)").min == 400
    assert _slider(at, "Dimensione chunk (caratteri)").max == 1600
    assert _slider(at, "Overlap (caratteri)").value == 400
    assert _slider(at, "Overlap (caratteri)").max == 400
    top_k = _slider(at, "Documenti per query")
    assert top_k.value == 15 and top_k.max >= 15

    # senza valori salvati: i predefiniti nuovi
    _restart()
    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    assert _slider(at, "Dimensione chunk (caratteri)").value == 1200
    assert _slider(at, "Overlap (caratteri)").value == 200
    assert _slider(at, "Documenti per query").value == 5


def _saved_conversation(conv_dir, folder, chat_id="20261206_100000"):
    from tests.test_kb_chat_indexer import _make_chat

    chat = _make_chat(chat_id, includi_in_kb=False)
    chat["knowledge_base"] = {
        "use_knowledge_base": True,
        "kb_folder_path": str(folder),
        "kb_extensions": [".md"],
        "kb_recursive": True,
        "kb_chunk_size": 2000,   # fuori dall'intervallo nuovo
        "kb_chunk_overlap": 200,
        "rag_top_k": 8,
    }
    (conv_dir / f"conv_{chat_id}.json").write_text(json.dumps(chat, ensure_ascii=False), encoding="utf-8")
    return chat_id


def _open_conversation(at, chat_id):
    sb = next(s for s in at.sidebar.selectbox if s.label == "Carica")
    sb.set_value(chat_id).run()
    assert not at.exception, at.exception
    next(b for b in at.sidebar.button if b.label == "📂 Carica").click().run()
    assert not at.exception, at.exception
    assert at.session_state["conversation_id"] == chat_id


def test_aprire_una_conversazione_con_la_stessa_cartella_non_reindicizza(monkeypatch, tmp_path):
    folder = _folder(tmp_path, "Vault_Finto", notes=3)
    indexed = _manager(folder)
    assert indexed.index_documents()
    chunk_count = indexed.get_stats()["chunk_count"]
    _restart()

    from rag import KnowledgeBaseManager

    calls = []
    monkeypatch.setattr(KnowledgeBaseManager, "index_documents", lambda self, *a, **k: calls.append(1) or False)

    conv_dir = tmp_path / "conversations"
    conv_dir.mkdir()
    chat_id = _saved_conversation(conv_dir, folder)
    at, _ = _app(monkeypatch, tmp_path)
    _open_conversation(at, chat_id)

    assert calls == [], "aprire una conversazione non deve reindicizzare"
    assert at.session_state["use_knowledge_base"] is True
    assert "kb_conversation_notice" not in at.session_state
    banner = next(s.value for s in at.success if "Knowledge Base ATTIVA" in s.value)
    assert f"Vault_Finto · 3 documenti | {chunk_count} chunks" in banner
    # lo stato del vault ricostruito dai dati dell'indice
    assert at.session_state["vault_file_count"] == 3
    assert at.session_state["active_vault"]["type"] == "folder"
    # la conversazione aveva chunk da 2000: il cursore si ferma al limite
    assert _slider(at, "Dimensione chunk (caratteri)").value == 1600
    assert _slider(at, "Documenti per query").value == 8


def test_aprire_una_conversazione_di_un_altra_cartella_avvisa_e_non_reindicizza(monkeypatch, tmp_path):
    indexed = _manager(_folder(tmp_path, "Vault_Finto", notes=3))
    assert indexed.index_documents()
    chunk_count = indexed.get_stats()["chunk_count"]
    other = _folder(tmp_path, "Altra_Cartella", notes=2)
    _restart()

    from rag import KnowledgeBaseManager

    calls = []
    monkeypatch.setattr(KnowledgeBaseManager, "index_documents", lambda self, *a, **k: calls.append(1) or False)

    conv_dir = tmp_path / "conversations"
    conv_dir.mkdir()
    chat_id = _saved_conversation(conv_dir, other)
    at, _ = _app(monkeypatch, tmp_path)
    _open_conversation(at, chat_id)

    assert calls == [], "mai un'indicizzazione partita da sola"
    notice = at.session_state["kb_conversation_notice"]
    assert "«Altra_Cartella», che non ha un indice" in notice
    assert "L'indice in uso è «Vault_Finto»" in notice
    assert "non parte da sola" in notice
    assert any(notice == w.value for w in at.sidebar.warning), "l'avviso si vede nella barra laterale"
    # l'indice è rimasto quello di prima
    _restart()
    stats = KnowledgeBaseManager().get_stats()
    assert index_info.source_name(stats["index"]) == "Vault_Finto"
    assert stats["chunk_count"] == chunk_count
    # lo stato del vault dice che cosa c'è nell'indice: Vault_Finto, non l'altra cartella
    assert at.session_state["vault_file_count"] == 3


def test_aprire_una_conversazione_senza_indice_avvisa_e_non_reindicizza(monkeypatch, tmp_path):
    from rag import KnowledgeBaseManager

    calls = []
    monkeypatch.setattr(KnowledgeBaseManager, "index_documents", lambda self, *a, **k: calls.append(1) or False)
    folder = _folder(tmp_path, "Vault_Finto", notes=3)
    conv_dir = tmp_path / "conversations"
    conv_dir.mkdir()
    chat_id = _saved_conversation(conv_dir, folder)
    at, _ = _app(monkeypatch, tmp_path)
    _open_conversation(at, chat_id)

    assert calls == []
    notice = at.session_state["kb_conversation_notice"]
    assert "«Vault_Finto», che non ha un indice" in notice
    assert "non c'è nessun altro indice" in notice and "non parte da sola" in notice
    assert KnowledgeBaseManager().get_stats()["chunk_count"] == 0


def test_la_funzione_della_barra_a_quattro_argomenti_non_c_e_piu():
    import inspect

    import ui.sidebar.conversations as conversations

    source = inspect.getsource(conversations)
    assert "index_documents" not in source
    assert "len(args) == 4" not in source
    assert not hasattr(conversations, "_has_heavy_kb")
