# tests/test_kb_chat_folders.py
# DeepAiUG v1.19.0 — giro 16, parte B: la KB Chat non lascia cartelle sul disco.
# ============================================================================
# core/kb_chat_indexer.py toglie la sua raccolta quando cambia il modello
# degli embedding. Fino alla 1.18.1 la cartella dell'indice tolto restava in
# knowledge_base/chat_kb_vectorstore, e «🧹 Libera spazio» non la guardava.
# Ora si cancella con la regola del giro 15 (rag/chroma_folders.py: figlia
# diretta, nome a UUID, non un collegamento, non un segmento vivo; se il
# database non si legge non si cancella niente), e «Libera spazio» conta e
# pulisce anche quella cartella.
# Modello finto, ChromaDB vero in cartelle temporanee, chat inventate.
# ============================================================================

import shutil
import uuid
from pathlib import Path

import pytest

from core import kb_chat_indexer
from rag import chroma_folders, embeddings, index_info
from tests.test_kb_chat_indexer import _make_chat
from tests.test_kb_index_visible import (  # noqa: F401  (fake_model è un fixture)
    _app, _folder, _manager, _restart, _sidebar_text, fake_model,
)


def _chat_vs() -> Path:
    return Path(kb_chat_indexer.CHAT_KB_PERSIST_PATH)


def _folders():
    return sorted(d.name for d in _chat_vs().iterdir() if d.is_dir())


def _live_folder():
    """La cartella dell'indice della raccolta viva della KB Chat."""
    segments = chroma_folders.segment_ids(_chat_vs(), kb_chat_indexer.CHAT_KB_COLLECTION)
    [found] = [s for s in segments if (_chat_vs() / s).is_dir()]
    return found


def _index_chats(n=3):
    """Abbastanza chunk perché ChromaDB scriva la cartella dell'indice sul disco."""
    total = 0
    for i in range(n):
        total += kb_chat_indexer.index_chat_to_kb(_make_chat(chat_id=f"chat_{i}", n_messages=40))
    assert total > 0
    return total


def _old_folder(size=2048):
    folder = _chat_vs() / str(uuid.uuid4())
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "data_level0.bin").write_bytes(b"x" * size)
    return folder


def _change_model(monkeypatch, tag):
    monkeypatch.setattr(embeddings, "EMBEDDING_MODEL_TAG", tag)
    _restart()


def _search(query="Messaggio assistant numero"):
    return [(r["metadata"].get("chat_id"), r["text"], round(r["distance"], 6))
            for r in kb_chat_indexer.search_chat_kb(query, top_k=5)]


def test_tre_cambi_di_modello_di_fila_lasciano_una_cartella_sola(monkeypatch):
    _index_chats()
    assert len(_folders()) == 1
    seen = {_live_folder()}
    for i in range(3):
        _change_model(monkeypatch, f"modello/finto-{i}")
        _index_chats()   # la raccolta vecchia si toglie, e con lei la sua cartella
        assert _folders() == [_live_folder()], f"dopo il cambio {i + 1}"
        seen.add(_live_folder())
    assert len(seen) == 4, "ogni volta un indice nuovo, con una cartella nuova"
    assert kb_chat_indexer.chat_kb_orphan_folders() == {"count": 0, "bytes": 0, "names": []}
    assert kb_chat_indexer.get_kb_chat_stats()["total_chunks"] > 0


def test_la_cartella_viva_e_quello_che_non_e_una_cartella_a_uuid_non_si_toccano(monkeypatch, tmp_path):
    _index_chats()
    live = _live_folder()
    orphan = _old_folder()
    # tutto quello che la regola non deve toccare
    (_chat_vs() / "appunti").mkdir()
    (_chat_vs() / "appunti" / "nota.txt").write_text("mia")
    (_chat_vs() / str(uuid.uuid4()).upper()).mkdir()
    target = tmp_path / "altrove"
    target.mkdir()
    link = _chat_vs() / str(uuid.uuid4())
    link.symlink_to(target, target_is_directory=True)
    nested = _chat_vs() / "appunti" / str(uuid.uuid4())
    nested.mkdir()
    kept = set(_folders()) - {orphan.name}

    found = kb_chat_indexer.chat_kb_orphan_folders()
    assert found["names"] == [orphan.name] and found["bytes"] == 2048
    before = _search()
    assert before

    result = kb_chat_indexer.remove_chat_kb_orphan_folders()
    assert result == {"count": 1, "bytes": 2048, "failed": 0}
    assert not orphan.exists() and set(_folders()) == kept and (_chat_vs() / live).is_dir()
    assert nested.is_dir() and target.is_dir()
    _restart()
    assert _search() == before, "la KB Chat risponde come prima della pulizia"


def test_se_il_database_non_si_legge_non_si_cancella_niente(monkeypatch):
    _index_chats()
    old = _live_folder()
    orphan = _old_folder()
    monkeypatch.setattr(chroma_folders, "db_query", lambda *a, **k: None)
    assert kb_chat_indexer.chat_kb_orphan_folders()["count"] == 0
    assert kb_chat_indexer.remove_chat_kb_orphan_folders()["count"] == 0
    # anche il cambio di modello: la raccolta si rifà, ma dal disco non si toglie niente
    _change_model(monkeypatch, "modello/finto-senza-database")
    _index_chats()
    assert orphan.is_dir() and (_chat_vs() / old).is_dir()


def test_se_la_cancellazione_fallisce_l_app_va_avanti_e_la_cartella_resta_per_libera_spazio(monkeypatch, capsys):
    _index_chats()
    old = _live_folder()

    def locked(path, *args, **kwargs):
        raise PermissionError(13, "il file è usato da un altro processo (finto)")

    with monkeypatch.context() as patch:
        patch.setattr(shutil, "rmtree", locked)
        patch.setattr(embeddings, "EMBEDDING_MODEL_TAG", "modello/finto-bloccato")
        _restart()
        assert _index_chats() > 0, "la KB Chat si rifà lo stesso"
        assert "non cancellata" in capsys.readouterr().out
        assert (_chat_vs() / old).is_dir()
        assert kb_chat_indexer.chat_kb_orphan_folders()["names"] == [old]
        assert kb_chat_indexer.remove_chat_kb_orphan_folders()["failed"] == 1
        assert _search()
        # quando il file si libera, «Libera spazio» la toglie
        patch.undo()
        monkeypatch.setattr(embeddings, "EMBEDDING_MODEL_TAG", "modello/finto-bloccato")
        _restart()
        assert kb_chat_indexer.remove_chat_kb_orphan_folders()["count"] == 1
        assert _folders() == [_live_folder()] and _search()


def test_senza_kb_chat_non_si_crea_e_non_si_conta_niente():
    assert not _chat_vs().exists()
    assert kb_chat_indexer.chat_kb_orphan_folders() == {"count": 0, "bytes": 0, "names": []}
    assert kb_chat_indexer.remove_chat_kb_orphan_folders() == {"count": 0, "bytes": 0, "failed": 0}
    assert not _chat_vs().exists(), "guardare non crea la cartella"


def test_il_vector_store_e_la_kb_chat_usano_la_stessa_regola(tmp_path):
    # il codice del giro 15 non è copiato: sta in rag/chroma_folders.py per tutti e due
    import inspect

    from rag import vector_store

    assert "rmtree" not in inspect.getsource(vector_store)
    assert "rmtree" not in inspect.getsource(kb_chat_indexer)
    assert vector_store.chroma_folders is kb_chat_indexer.chroma_folders is chroma_folders
    assert chroma_folders.merge_results(
        {"count": 2, "bytes": 10, "names": ["a", "b"]}, {"count": 1, "bytes": 5, "names": ["c"]}
    ) == {"count": 3, "bytes": 15}


def test_nell_app_libera_spazio_conta_e_pulisce_anche_la_kb_chat_con_una_riga_sola(monkeypatch, tmp_path):
    folder = _folder(tmp_path, "Vault_Finto", notes=3)
    indexed = _manager(folder)
    assert indexed.index_documents()
    vs = Path(indexed.vector_store.persist_path)
    _restart()

    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)   # sposta la KB Chat in tmp_path/chat_kb_vs
    assert not any(b.label == "🧹 Libera spazio" for b in at.sidebar.button)
    _index_chats()
    live = _live_folder()
    before = _search()
    old_chat = [_old_folder(size=3 * 1024 * 1024) for _ in range(2)]
    old_kb = vs / str(uuid.uuid4())
    old_kb.mkdir()
    (old_kb / "data_level0.bin").write_bytes(b"x" * 1024 * 1024)

    at.run()
    assert not at.exception, at.exception
    side = _sidebar_text(at)
    assert side.count("cartelle di indici vecchi") == 1, "una riga sola"
    assert "3 cartelle di indici vecchi, 7,0 MB" in side

    def click(label):
        next(b for b in at.sidebar.button if b.label == label).click().run()
        assert not at.exception, at.exception

    click("🧹 Libera spazio")
    assert all(f.is_dir() for f in old_chat + [old_kb]), "senza la conferma non si cancella"
    assert "Cancellare dal disco 3 cartelle di indici vecchi, 7,0 MB?" in _sidebar_text(at)
    click("✅ Libera spazio")
    assert not any(f.exists() for f in old_chat + [old_kb])
    side = _sidebar_text(at)
    assert "🧹 Spazio liberato: tolte 3 cartelle di indici vecchi, 7,0 MB." in side
    assert _folders() == [live] and "Sorgente: **Vault_Finto**" in side
    # (AppTest somma il giro interrotto da st.rerun e quello nuovo, e in un contenitore
    # tiene quello che il giro interrotto aveva disegnato in più; il browser lo toglie.
    # Un giro pulito dà la pagina com'è.)
    at.run()
    assert not any(b.label == "🧹 Libera spazio" for b in at.sidebar.button)
    _restart()
    assert _search() == before
    assert index_info.cleaned_text({"count": 3, "bytes": 7 * 1024 * 1024, "failed": 0, "blocked": None}) in side
