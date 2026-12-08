# tests/test_kb_incremental.py
# DeepAiUG v1.18.0 — giro 13: solo i file cambiati, e la ripresa.
# ============================================================================
# Fino alla 1.17.0 un indice si poteva solo rifare per intero. Qui: «Aggiorna»
# confronta la cartella con l'indice e ricalcola solo i file nuovi o cambiati;
# un'indicizzazione interrotta riprende da dove era arrivata.
# Il criterio di tutti i casi: dopo «Aggiorna» nell'indice ci sono ESATTAMENTE
# i chunk di una ricostruzione da capo (percorso relativo, numero, testo e
# dati del file), e si contano gli embedding calcolati.
# Modello FINTO (vettori a 4 dimensioni, registra i testi che gli arrivano),
# ChromaDB vero in cartelle temporanee (tests/conftest.py), documenti
# inventati, niente rete.
# ============================================================================

import hashlib
import os
import shutil
from pathlib import Path

import pytest

from rag import embeddings, incremental, index_info
from tests.test_kb_index_visible import FAKE_LIMIT, FakeHelper, _folder, _manager, _restart
from tests.test_kb_more_indexes import _all_collections, _legacy_collection, _new_manager


class SpyHelper(FakeHelper):
    """Il modello finto, che in più ricorda i testi di cui ha calcolato l'embedding
    (in un elenco solo, che resta anche quando il modello si «ricarica»)."""

    texts = []

    def encode_passages(self, texts):
        SpyHelper.texts.extend(texts)
        return super().encode_passages(texts)


@pytest.fixture(autouse=True)
def fake_model(monkeypatch):
    monkeypatch.setattr(embeddings, "_EmbeddingsHelper", SpyHelper)
    SpyHelper.texts = []
    _restart()
    yield
    _restart()


def _note(folder, rel_path, words=90, word="parola"):
    path = Path(folder) / rel_path
    path.parent.mkdir(parents=True, exist_ok=True)
    body = " ".join(f"{word}{i}" for i in range(words))
    path.write_text(f"# {path.stem}\n\n{body}\n", encoding="utf-8")
    return path


def _stored(collection):
    """Che cosa c'è nella raccolta: {(rel_path, numero): (testo, dimensione, data, impronta)}."""
    got = collection.get(include=["documents", "metadatas"])
    stored = {}
    for text, meta in zip(got["documents"], got["metadatas"]):
        key = (meta["rel_path"], meta["chunk_index"])
        assert key not in stored, f"doppione: {key}"
        stored[key] = (text, meta["file_size"], meta["file_mtime_ns"], meta["file_hash"])
    assert len(stored) == len(got["ids"]) == len(set(got["ids"]))
    return stored


def _rebuilt(folder, tmp_path, monkeypatch, chunk_size=200, chunk_overlap=50):
    """Una ricostruzione da capo della stessa cartella, in un altro database."""
    with monkeypatch.context() as patch:
        patch.setattr("rag.vector_store.KNOWLEDGE_BASE_DIR", tmp_path / f"kb_da_capo_{os.urandom(3).hex()}")
        manager = _manager(folder, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        assert manager.index_documents()
        return _stored(manager.vector_store.collection), manager.get_stats()


def _encoded():
    return list(SpyHelper.texts)


def _index(folder, **kwargs):
    manager = _manager(folder, **kwargs)
    assert manager.index_documents()
    return manager, manager.get_stats()["index_name"]


def _texts_of(collection, rel_path):
    return set(collection.get(where={"rel_path": rel_path}, include=["documents"])["documents"])


# ============================================================================
# 1. «Aggiorna»: un caso alla volta, sempre confrontato con una ricostruzione
# ============================================================================

def _new_file(folder):
    _note(folder, "nuova.md", word="novita")
    return {"new": 1, "unchanged": 3}, {"nuova.md"}


def _changed_file(folder):
    _note(folder, "nota_1.md", words=140, word="cambiata")
    return {"changed": 1, "unchanged": 2}, {"nota_1.md"}


def _removed_file(folder):
    (folder / "nota_2.md").unlink()
    return {"removed": 1, "unchanged": 2}, set()


def _renamed_file(folder):
    (folder / "nota_0.md").rename(folder / "rinominata.md")
    # un file rinominato è un file tolto più uno nuovo; i suoi vettori si riusano
    return {"new": 1, "removed": 1, "unchanged": 2}, set()


def _touched_file(folder):
    path = folder / "nota_1.md"
    os.utime(path, ns=(path.stat().st_atime_ns, path.stat().st_mtime_ns + 5_000_000_000))
    return {"touched": 1, "unchanged": 2}, set()


def _file_in_subfolder(folder):
    _note(folder, "progetti/cliente/verbale.md", word="riunione")
    return {"new": 1, "unchanged": 3}, {"progetti/cliente/verbale.md"}


def _file_becomes_excluded(folder):
    # «archivio» è fra le cartelle escluse registrate con l'indice
    (folder / "archivio").mkdir()
    (folder / "nota_2.md").rename(folder / "archivio" / "nota_2.md")
    # (spostato: al suo vecchio posto non c'è più, quindi non conta fra gli
    # «esclusi o nascosti», che sono i file rimasti dov'erano)
    return {"removed": 1, "unchanged": 2}, set()


def _moved_file(folder):
    (folder / "sotto").mkdir()
    (folder / "nota_2.md").rename(folder / "sotto" / "nota_2.md")
    return {"new": 1, "removed": 1, "unchanged": 2}, set()


def _file_emptied(folder):
    (folder / "nota_0.md").write_text("", encoding="utf-8")
    return {"removed": 1, "unchanged": 2}, set()


@pytest.mark.parametrize("change", [
    _new_file, _changed_file, _removed_file, _renamed_file, _touched_file,
    _file_in_subfolder, _file_becomes_excluded, _moved_file, _file_emptied,
])
def test_dopo_aggiorna_l_indice_e_quello_di_una_ricostruzione(tmp_path, monkeypatch, change):
    from rag import KnowledgeBaseManager, LocalFolderAdapter, TextChunker

    folder = _folder(tmp_path, "Vault_Finto", notes=3)
    manager = KnowledgeBaseManager()
    manager.set_chunker(TextChunker(chunk_size=200, chunk_overlap=50))
    config = {"folder_path": str(folder), "extensions": [".md"], "recursive": True,
              "exclude_patterns": ["archivio"]}
    manager.set_adapter(LocalFolderAdapter(config))
    assert manager.index_documents()
    name = manager.get_stats()["index_name"]
    before = _stored(manager.vector_store.collection)
    info_before = manager.get_stats()["index"]
    already = len(_encoded())

    expected_counts, recomputed_files = change(folder)

    plans = []
    result = manager.update_index(name, plan_callback=lambda *a: plans.append(a))
    assert result["status"] == "done", result
    counts = {k: v for k, v in result["counts"].items() if v}
    assert counts == expected_counts
    encoded = _encoded()[already:]

    # esattamente i chunk di una ricostruzione da capo, con i dati dei file
    with monkeypatch.context() as patch:
        patch.setattr("rag.vector_store.KNOWLEDGE_BASE_DIR", tmp_path / "kb_da_capo")
        fresh = KnowledgeBaseManager()
        fresh.set_chunker(TextChunker(chunk_size=200, chunk_overlap=50))
        fresh.set_adapter(LocalFolderAdapter(config))
        assert fresh.index_documents()
        rebuilt, rebuilt_stats = _stored(fresh.vector_store.collection), fresh.get_stats()
    manager = _new_manager()
    collection = manager.vector_store.collection
    after = _stored(collection)
    assert after == rebuilt
    stats = manager.get_stats()
    assert (stats["document_count"], stats["chunk_count"]) == (
        rebuilt_stats["document_count"], rebuilt_stats["chunk_count"])

    # gli embedding: solo per i chunk dei file nuovi o cambiati, zero per gli altri
    wanted = {text for (rel, _), (text, *_rest) in after.items() if rel in recomputed_files}
    assert set(encoded) == wanted and len(encoded) == len(wanted) == result["computed"]
    # i file rimasti uguali non sono stati nemmeno riscritti
    for key, value in before.items():
        if key in after and key[0] not in recomputed_files and change is not _touched_file:
            assert after[key] == value

    # che cosa ha trovato si dice prima di cominciare, con i chunk da ricalcolare
    [(found, to_compute, estimate)] = plans
    assert found == result["counts"] and to_compute == len(wanted) and estimate >= 0
    # il riepilogo resta registrato con l'indice
    assert stats["index"]["last_update"] == result["summary"]
    assert result["summary"].split(" · ")[0] == index_info.found_text(result["counts"])
    assert stats["index"]["at"] > info_before["at"]
    assert "updating" not in stats["index"]


def test_un_file_rinominato_riusa_i_vettori_e_un_file_toccato_aggiorna_solo_la_data(tmp_path):
    folder = _folder(tmp_path, "Vault_Finto", notes=3)
    manager, name = _index(folder)
    already = len(_encoded())
    vectors_before = manager.vector_store.collection.get(
        where={"rel_path": "nota_0.md"}, include=["documents", "embeddings"])

    (folder / "nota_0.md").rename(folder / "rinominata.md")
    touched = folder / "nota_1.md"
    new_time = touched.stat().st_mtime_ns + 7_000_000_000
    os.utime(touched, ns=(new_time, new_time))
    ids_touched = sorted(manager.vector_store.collection.get(where={"rel_path": "nota_1.md"})["ids"])

    result = manager.update_index(name)
    assert result["status"] == "done"
    assert len(_encoded()) == already, "nessun embedding: stessa impronta, stessi vettori"
    assert result["computed"] == 0 and result["reused"] == len(vectors_before["ids"])
    assert "nessun chunk ricalcolato" in result["summary"] and "riusati da file uguali" in result["summary"]
    assert "1 toccato senza cambiare" in result["summary"]

    collection = _new_manager().vector_store.collection
    renamed = collection.get(where={"rel_path": "rinominata.md"}, include=["documents", "embeddings", "metadatas"])
    old = dict(zip(vectors_before["documents"], [list(v) for v in vectors_before["embeddings"]]))
    assert {t: list(v) for t, v in zip(renamed["documents"], renamed["embeddings"])} == old
    assert all(m["filename"] == "rinominata.md" and m["source"].endswith("/rinominata.md")
               for m in renamed["metadatas"])
    assert collection.get(where={"rel_path": "nota_0.md"})["ids"] == []
    # il file toccato: stessi chunk, stessi ID, la data nuova
    again = collection.get(where={"rel_path": "nota_1.md"}, include=["metadatas"])
    assert sorted(again["ids"]) == ids_touched
    assert {m["file_mtime_ns"] for m in again["metadatas"]} == {new_time}

    # al giro dopo non c'è più niente da fare
    assert _new_manager().update_index(name)["status"] == "nothing"


def test_senza_cambiamenti_non_fa_niente_e_lo_dice(tmp_path):
    folder = _folder(tmp_path, "Vault_Finto", notes=3)
    manager, name = _index(folder)
    info_before = manager.get_stats()["index"]
    ids_before = sorted(manager.vector_store.collection.get()["ids"])
    already = len(_encoded())

    result = manager.update_index(name)
    assert result["status"] == "nothing"
    assert result["message"] == "✅ Niente da aggiornare: 3 file invariati"
    assert len(_encoded()) == already
    manager = _new_manager()
    assert manager.get_stats()["index"] == info_before, "i dati dell'indice non si toccano"
    assert sorted(manager.vector_store.collection.get()["ids"]) == ids_before


def test_gli_id_nuovi_vengono_dal_percorso_relativo(tmp_path):
    from rag.models import Chunk, Document

    folder = _folder(tmp_path, "Vault_Finto", notes=2)
    manager, _ = _index(folder)
    got = manager.vector_store.collection.get(include=["metadatas"])
    for chunk_id, meta in zip(got["ids"], got["metadatas"]):
        wanted = hashlib.md5(f"rel\n{meta['rel_path']}\n{meta['chunk_index']}".encode()).hexdigest()
        assert chunk_id == wanted
        # ogni chunk sa quanti chunk ha il suo file: serve a riconoscere un file a metà
        assert meta["file_chunks"] == sum(1 for m in got["metadatas"] if m["rel_path"] == meta["rel_path"])
    # spostando il vault gli ID non cambiano; senza rel_path (wiki, chat) restano quelli di prima
    moved = tmp_path / "altrove"
    shutil.copytree(folder, moved)
    other, _ = _index(moved)
    assert sorted(other.vector_store.collection.get()["ids"]) == sorted(got["ids"])
    page = Document("mediawiki://wiki/Pagina", "testo")
    assert Chunk("un pezzo", page, 0, 0, 8).id == hashlib.md5(b"mediawiki://wiki/Pagina_0_un pezzo").hexdigest()


# ============================================================================
# 2. La promessa della 1.17.0: un indice fatto con la 1.17.0 si aggiorna com'è
# ============================================================================

def _index_as_1_17_0(folder, monkeypatch, **kwargs):
    """
    Un indice come lo scriveva la 1.17.0: gli ID dal percorso assoluto, dal
    numero e dai primi 50 caratteri; niente file_chunks nei chunk; niente
    seconds_chunks fra i dati dell'indice.
    """
    from rag.chunker import TextChunker
    from rag.models import Chunk

    def old_id(self):
        content = f"{self.document.path}_{self.chunk_index}_{self.text[:50]}"
        return hashlib.md5(content.encode()).hexdigest()

    real_chunk = TextChunker.chunk_document

    def old_chunk(self, document):
        chunks = real_chunk(self, document)
        document.metadata.pop("file_chunks", None)
        return chunks

    with monkeypatch.context() as patch:
        patch.setattr(Chunk, "_generate_id", old_id)
        patch.setattr(TextChunker, "chunk_document", old_chunk)
        manager, name = _index(folder, **kwargs)
    store = manager.vector_store
    info = {k: v for k, v in store.read_info(name).items() if k != "seconds_chunks"}
    assert store.write_info(store.open_index(name), info)
    got = store.collection.get(include=["metadatas"])
    assert all("file_chunks" not in m for m in got["metadatas"])
    return manager, name, sorted(got["ids"])


def test_un_indice_fatto_con_la_1_17_0_si_aggiorna_senza_doppioni_ne_orfani(tmp_path, monkeypatch):
    folder = _folder(tmp_path, "Vault_Finto", notes=5)
    _, name, old_ids = _index_as_1_17_0(folder, monkeypatch)
    manager = _new_manager()
    ids_of = lambda rel: sorted(manager.vector_store.collection.get(where={"rel_path": rel})["ids"])  # noqa: E731
    untouched_ids = ids_of("nota_0.md")
    changed_old_ids = ids_of("nota_1.md")
    already = len(_encoded())

    # niente da fare: l'indice della 1.17.0 è riconosciuto com'è, senza ricalcolare
    assert manager.update_index(name)["status"] == "nothing"
    assert len(_encoded()) == already

    _note(folder, "nota_1.md", words=120, word="cambiata")
    _note(folder, "nuova.md", word="novita")
    (folder / "nota_4.md").unlink()
    result = manager.update_index(name)
    assert result["status"] == "done"
    assert {k: v for k, v in result["counts"].items() if v} == {"new": 1, "changed": 1, "removed": 1, "unchanged": 3}
    encoded = set(_encoded()[already:])

    manager = _new_manager()
    collection = manager.vector_store.collection
    after = _stored(collection)  # controlla anche che non ci siano doppioni
    rebuilt, rebuilt_stats = _rebuilt(folder, tmp_path, monkeypatch)
    assert after == rebuilt
    assert manager.get_stats()["chunk_count"] == rebuilt_stats["chunk_count"]
    # nessun orfano: i file nell'indice sono quelli della cartella
    assert {rel for rel, _ in after} == {p.name for p in folder.glob("*.md")}
    # i due tipi di ID convivono: i file non toccati tengono gli ID vecchi,
    # quello cambiato ha gli ID nuovi e nessuno dei suoi vecchi è rimasto
    assert ids_of("nota_0.md") == untouched_ids and set(untouched_ids) <= set(old_ids)
    all_ids = set(collection.get()["ids"])
    assert not set(changed_old_ids) & all_ids
    assert set(ids_of("nota_1.md")).isdisjoint(old_ids)
    # embedding solo per il file cambiato e per quello nuovo
    assert encoded == _texts_of(collection, "nota_1.md") | _texts_of(collection, "nuova.md")

    # e poi si aggiorna ancora, come un indice nuovo
    _note(folder, "nota_0.md", word="ancora")
    assert manager.update_index(name)["status"] == "done"
    assert _stored(_new_manager().vector_store.collection) == _rebuilt(folder, tmp_path, monkeypatch)[0]


def test_un_indice_senza_i_dati_per_file_va_rifatto_una_volta(tmp_path):
    folder = _legacy_collection(tmp_path, with_source=True)
    manager = _new_manager()
    [entry] = manager.list_indexes()
    before = manager.vector_store.collection.get(include=["documents", "metadatas"])
    for i in range(4):
        _note(folder, f"nota_{i}.md")

    result = manager.update_index(entry["name"])
    assert result["status"] == "rebuild"
    assert "va rifatto una volta" in result["message"] and "1.17.0" in result["message"]
    assert manager.vector_store.collection.get(include=["documents", "metadatas"]) == before
    assert manager.list_indexes()[0]["info"] == entry["info"]


def test_scan_trova_i_chunk_senza_dati_anche_se_sono_pochi(tmp_path):
    # un indice misto (non dovrebbe esistere): basta un chunk senza dati per non fidarsi
    folder = _folder(tmp_path, "Vault_Finto", notes=2)
    manager, name = _index(folder)
    collection = manager.vector_store.collection
    collection.add(ids=["orfano"], documents=["un chunk di prima"], embeddings=[[1.0, 1.0, 1.0, 1.0]],
                   metadatas=[{"source": "/da/qualche/parte.md"}])
    files, without_data, total = incremental.scan_index(collection)
    assert without_data == 1 and total == collection.count() and set(files) == {"nota_0.md", "nota_1.md"}
    _note(folder, "nuova.md")
    assert manager.update_index(name)["status"] == "rebuild"
    assert collection.get(where={"rel_path": "nuova.md"})["ids"] == []


# ============================================================================
# 4. Quando l'aggiornamento parziale non vale
# ============================================================================

def test_con_parametri_diversi_aggiorna_non_parte_e_dice_che_cosa_e_cambiato(tmp_path, monkeypatch):
    from rag import LocalFolderAdapter, TextChunker

    folder = _folder(tmp_path, "Vault_Finto", notes=3)
    manager, name = _index(folder)
    before = _stored(manager.vector_store.collection)
    info_before = manager.get_stats()["index"]
    _note(folder, "nuova.md")
    already = len(_encoded())

    def refused(**kwargs):
        result = manager.update_index(name, **kwargs)
        assert result["status"] == "rebuild", result
        assert "Va rifatto" in result["message"]
        assert _stored(manager.vector_store.collection) == before
        assert len(_encoded()) == already
        return result

    result = refused(chunker=TextChunker(chunk_size=400, chunk_overlap=0))
    assert result["reasons"] == ["la dimensione dei chunk (era 200, ora 400)", "la sovrapposizione (era 50, ora 0)"]
    assert "la dimensione dei chunk (era 200, ora 400)" in result["message"]

    def adapter(**extra):
        return LocalFolderAdapter({"folder_path": str(folder), "extensions": [".md"], "recursive": True, **extra})

    [reason] = refused(adapter=adapter(extensions=[".md", ".txt"]))["reasons"]
    assert reason == "le estensioni (erano .md; ora .md, .txt)"
    # v1.19.0 — le cartelle escluse non sono più un motivo per rifare
    wanted = manager._wanted(adapter(exclude_patterns=["bozze"]), manager._from_info(info_before)[1])
    assert wanted["exclusions"] == ["bozze"] and index_info.rebuild_reasons(info_before, wanted) == []
    [reason] = refused(adapter=adapter(recursive=False))["reasons"]
    assert reason == "le sottocartelle (prima comprese, ora escluse)"

    # v1.19.0 — la cartella diventa un vault Obsidian: fino alla 1.18.1 le
    # esclusioni di serie del vault si aggiungevano da sole a quelle
    # registrate, e l'indice risultava «da rifare». Ora vale l'elenco
    # registrato con l'indice, così com'è: non è un motivo.
    (folder / ".obsidian").mkdir()
    assert index_info.rebuild_reasons(info_before, manager._wanted(*manager._from_info(info_before))) == []
    shutil.rmtree(folder / ".obsidian")

    # il modello degli embedding
    with monkeypatch.context() as patch:
        patch.setattr(embeddings, "EMBEDDING_MODEL_TAG", "modello/nuovo-finto")
        manager = _new_manager()
        result = manager.update_index(name)
        assert result["status"] == "rebuild" and "il modello degli embedding" in result["reasons"][0]
        assert "nuovo-finto" in result["message"]

    # con i parametri registrati (quelli che usa il pannello) parte
    manager = _new_manager()
    assert manager.get_stats()["index"] == info_before
    assert manager.update_index(name)["status"] == "done"


def test_aggiorna_usa_i_parametri_registrati_non_quelli_del_manager(tmp_path, monkeypatch):
    from rag import TextChunker

    folder = _folder(tmp_path, "Vault_Finto", notes=3)
    _, name = _index(folder, chunk_size=200, chunk_overlap=50)
    manager = _new_manager()
    manager.set_chunker(TextChunker(chunk_size=1200, chunk_overlap=200))  # i cursori del pannello
    _note(folder, "nuova.md", words=200)
    assert manager.update_index(name)["status"] == "done"
    assert _stored(manager.vector_store.collection) == _rebuilt(folder, tmp_path, monkeypatch, 200, 50)[0]
    assert index_info.format_params(manager.get_stats()["index"]) == "200/50"


def test_per_una_wiki_aggiorna_non_c_e(tmp_path, monkeypatch):
    from rag import KnowledgeBaseManager, MediaWikiAdapter, TextChunker
    from rag.models import Document

    adapter = MediaWikiAdapter({"url": "https://wiki.example.com", "api_path": "/w/api.php"})
    pages = [Document(f"mediawiki://https://wiki.example.com/wiki/Pagina_{i}", "testo della pagina " * 40)
             for i in range(3)]
    monkeypatch.setattr(adapter, "load_documents", lambda *a, **k: pages)
    manager = KnowledgeBaseManager()
    manager.set_chunker(TextChunker(chunk_size=200, chunk_overlap=50))
    manager.set_adapter(adapter)
    assert manager.index_documents()
    name = manager.get_stats()["index_name"]
    result = manager.update_index(name)
    assert result["status"] == "rebuild" and "si rifà per intero" in result["message"]
    # e una wiki interrotta non lascia niente da riprendere (resta come nella 1.17.0)
    assert manager.list_interrupted() == []


# ============================================================================
# 5. La cartella che non si vede
# ============================================================================

def test_se_la_cartella_non_c_e_aggiorna_non_toglie_niente(tmp_path):
    folder = _folder(tmp_path, "Vault_Finto", notes=3)
    manager, name = _index(folder)
    before = _stored(manager.vector_store.collection)
    info_before = manager.get_stats()["index"]

    folder.rename(tmp_path / "Disco_Staccato")
    result = manager.update_index(name)
    assert result["status"] == "missing"
    assert "non si vede" in result["message"] and "Non ho tolto niente" in result["message"]
    manager = _new_manager()
    assert _stored(manager.vector_store.collection) == before
    assert manager.get_stats()["index"] == info_before
    assert manager.search("parola"), "l'indice si interroga ancora"


def test_se_piu_della_meta_dei_file_e_sparita_chiede_conferma(tmp_path, monkeypatch):
    folder = _folder(tmp_path, "Vault_Finto", notes=6)
    manager, name = _index(folder)
    before = _stored(manager.vector_store.collection)

    # la metà esatta non basta a far scattare la domanda
    for i in (0, 1, 2):
        (folder / f"nota_{i}.md").rename(tmp_path / f"via_{i}.md")
    plan = incremental.make_plan(manager.vector_store.collection, *manager._from_info(manager.get_stats()["index"]))
    assert len(plan.removed) == 3 and not plan.mostly_missing

    (folder / "nota_3.md").rename(tmp_path / "via_3.md")
    result = manager.update_index(name)
    assert result["status"] == "confirm" and (result["missing"], result["indexed"]) == (4, 6)
    assert "4 file su 6" in result["message"] and "Li tolgo dall'indice?" in result["message"]
    assert _stored(manager.vector_store.collection) == before, "senza conferma non toglie niente"

    # una cartella che c'è ma è vuota (il punto di montaggio di un disco staccato)
    for i in (4, 5):
        (folder / f"nota_{i}.md").rename(tmp_path / f"via_{i}.md")
    assert manager.update_index(name)["status"] == "confirm"
    for i in (4, 5):
        (tmp_path / f"via_{i}.md").rename(folder / f"nota_{i}.md")

    result = manager.update_index(name, confirm_missing=True)
    assert result["status"] == "done" and result["counts"]["removed"] == 4
    assert _stored(_new_manager().vector_store.collection) == _rebuilt(folder, tmp_path, monkeypatch)[0]


# ============================================================================
# 6. La ripresa
# ============================================================================

def _stop_after(monkeypatch, collection, good_calls, error):
    """La raccolta accetta `good_calls` blocchi, poi dà `error` (l'app chiusa, il disco pieno)."""
    calls = []
    real_add = collection.add

    def flaky_add(**kwargs):
        calls.append(len(kwargs["ids"]))
        if len(calls) > good_calls:
            raise error
        real_add(**kwargs)

    monkeypatch.setattr(collection, "add", flaky_add)
    return calls


def test_aggiornamento_interrotto_a_meta_di_un_file_e_ripreso(tmp_path, monkeypatch):
    folder = _folder(tmp_path, "Vault_Finto", notes=4)
    manager, name = _index(folder)
    other, other_name = _index(_folder(tmp_path, "Altro", notes=2))
    other_before = _stored(other.vector_store.collection)
    manager = _new_manager()
    manager.use_index(name)

    # tre file cambiano; l'app viene chiusa dopo due blocchi da 4 chunk
    for i in (0, 1, 2):
        _note(folder, f"nota_{i}.md", words=150, word=f"cambiata{i}x")
    monkeypatch.setattr("rag.vector_store.EMBED_BATCH_SIZE", 4)
    real_open = manager.vector_store.open_index

    def open_and_stop(index_name):
        collection = real_open(index_name)
        _stop_after(monkeypatch, collection, 2, KeyboardInterrupt())
        return collection

    with monkeypatch.context() as patch:
        patch.setattr(manager.vector_store, "open_index", open_and_stop)
        with pytest.raises(KeyboardInterrupt):
            manager.update_index(name)

    # l'indice resta interrogabile, e si vede che l'ultimo aggiornamento è a metà
    manager = _new_manager()
    manager.use_index(name)
    assert manager.search("parola")
    assert manager.get_stats()["index"]["updating"] == 1
    files, _, _ = incremental.scan_index(manager.vector_store.collection)
    halves = sorted(rel for rel, item in files.items() if item.half)
    assert halves, "almeno un file ha solo una parte dei suoi chunk"
    assert not any(files[f"nota_{i}.md"].half for i in (3,)), "il file non toccato è intero"
    assert not manager.vector_store.is_working(name), "il segno «ci sto scrivendo» non resta"

    # al giro dopo il file a metà è riconosciuto e rifatto, mai lasciato con metà dei chunk
    already = len(_encoded())
    result = manager.update_index(name)
    assert result["status"] == "done"
    assert result["counts"]["half"] == len(halves) >= 1
    assert "a metà" in result["summary"]
    encoded_after = set(_encoded()[already:])
    manager = _new_manager()
    manager.use_index(name)
    assert _stored(manager.vector_store.collection) == _rebuilt(folder, tmp_path, monkeypatch)[0]
    assert "updating" not in manager.get_stats()["index"]
    # non si ricalcola quello che era già stato scritto per intero
    done_before = [f"nota_{i}.md" for i in (0, 1, 2) if f"nota_{i}.md" not in halves and f"nota_{i}.md" in files
                   and files[f"nota_{i}.md"].file_hash is not None
                   and files[f"nota_{i}.md"].file_hash == _hash(folder / f"nota_{i}.md")]
    for rel in done_before:
        assert not _texts_of(manager.vector_store.collection, rel) & encoded_after
    # l'altra sorgente non è stata toccata
    manager.use_index(other_name)
    assert _stored(manager.vector_store.collection) == other_before


def _hash(path):
    from rag.models import file_fingerprint

    return file_fingerprint(path)


def test_aggiornamento_fermato_da_un_errore_lo_dice_e_si_finisce_al_giro_dopo(tmp_path, monkeypatch):
    folder = _folder(tmp_path, "Vault_Finto", notes=3)
    manager, name = _index(folder)
    for i in (0, 1):
        _note(folder, f"nota_{i}.md", words=150, word=f"cambiata{i}x")
    monkeypatch.setattr("rag.vector_store.EMBED_BATCH_SIZE", 4)
    real_open = manager.vector_store.open_index
    with monkeypatch.context() as patch:
        def open_and_fail(index_name):
            collection = real_open(index_name)
            _stop_after(patch, collection, 1, RuntimeError("disco pieno (finto)"))
            return collection

        patch.setattr(manager.vector_store, "open_index", open_and_fail)
        result = manager.update_index(name)
    assert result["status"] == "error"
    assert "disco pieno (finto)" in result["message"] and "premi di nuovo «Aggiorna»" in result["message"]
    assert manager.search("parola")
    assert manager.update_index(name)["status"] == "done"
    assert _stored(_new_manager().vector_store.collection) == _rebuilt(folder, tmp_path, monkeypatch)[0]


def _interrupted_first_indexing(tmp_path, monkeypatch, notes=8, good_calls=5, error=None, name="Vault_Finto"):
    """Una prima indicizzazione fermata a metà: gruppi piccoli, blocchi da 4."""
    folder = _folder(tmp_path, name, notes=notes)
    monkeypatch.setattr("rag.vector_store.EMBED_BATCH_SIZE", 4)
    monkeypatch.setattr(incremental, "GROUP_CHUNKS", 10)
    manager = _manager(folder)
    real_begin = manager.vector_store.begin_index

    def begin_and_stop(index_name):
        provisional = real_begin(index_name)
        _stop_after(monkeypatch, provisional, good_calls, error or KeyboardInterrupt())
        return provisional

    with monkeypatch.context() as patch:
        patch.setattr(manager.vector_store, "begin_index", begin_and_stop)
        if error is None:
            with pytest.raises(KeyboardInterrupt):
                manager.index_documents()
        else:
            assert manager.index_documents() is False
    return folder, index_info.collection_name("local", str(folder.resolve()))


def test_prima_indicizzazione_interrotta_e_ripresa_con_un_file_cambiato_nel_frattempo(tmp_path, monkeypatch):
    folder, name = _interrupted_first_indexing(tmp_path, monkeypatch, good_calls=9)

    # dopo il riavvio la provvisoria c'è ancora (fino alla 1.17.0 si buttava), e dice a che punto è
    manager = _new_manager()
    assert manager.list_indexes() == [], "una provvisoria non è un indice"
    [item] = manager.list_interrupted()
    assert item["name"] == name + ".tmp" and item["final"] == name and not item["working"] and not item["stale"]
    info = item["info"]
    assert info["files_total"] == 8 and 0 < info["files_done"] < 8
    assert info["building"] == 1 and "at" not in info
    assert index_info.interrupted_text(item) == (
        f"Indicizzazione di «Vault_Finto» interrotta: {info['files_done']} file su 8")
    written, _, _ = incremental.scan_index(manager.vector_store.open_index(item["name"]))
    whole = sorted(rel for rel, f in written.items() if not f.half)
    assert len(whole) >= info["files_done"] >= 2, "i gruppi scritti sono lavoro salvato"

    # nel frattempo: un file già scritto cambia, uno già scritto sparisce, uno nuovo arriva
    _note(folder, whole[0], words=130, word="cambiata")
    (folder / whole[1]).unlink()
    _note(folder, "arrivata_dopo.md", word="novita")
    kept = set(whole[2:])
    assert len(kept) >= 2
    already = len(_encoded())

    plans = []
    result = manager.resume_index(item["name"], plan_callback=lambda *a: plans.append(a))
    assert result["status"] == "done", result
    encoded = set(_encoded()[already:])

    manager = _new_manager()
    assert manager.list_interrupted() == [] and _all_collections(manager) == [name]
    [entry] = manager.list_indexes()
    collection = manager.vector_store.collection
    rebuilt, rebuilt_stats = _rebuilt(folder, tmp_path, monkeypatch)
    assert _stored(collection) == rebuilt
    assert (entry["document_count"], entry["chunk_count"]) == (8, rebuilt_stats["chunk_count"])
    assert "building" not in entry["info"] and "files_done" not in entry["info"] and entry["info"]["at"]
    assert entry["info"]["over_limit"] == rebuilt_stats["index"]["over_limit"]
    # il lavoro salvato: i file già scritti e rimasti uguali non si ricalcolano
    for rel in kept:
        assert not _texts_of(collection, rel) & encoded
    assert _texts_of(collection, whole[0]) <= encoded, "quello cambiato nel frattempo sì"
    [(documents, to_compute, _)] = plans
    assert documents == 8 and to_compute == len(encoded)
    assert len(encoded) <= rebuilt_stats["chunk_count"] - sum(len(_texts_of(collection, rel)) for rel in kept)
    # i secondi registrati sono di tutti i chunk calcolati, prima e dopo la ripresa
    assert entry["info"]["seconds_chunks"] >= len(encoded)


def test_rifai_interrotto_l_indice_vecchio_resta_in_uso_fino_alla_fine_della_ripresa(tmp_path, monkeypatch):
    folder = _folder(tmp_path, "Vault_Finto", notes=8)
    first, name = _index(folder)
    info_before = first.get_stats()["index"]
    ids_before = sorted(first.vector_store.collection.get()["ids"])
    _note(folder, "nuova.md", word="novita")

    monkeypatch.setattr("rag.vector_store.EMBED_BATCH_SIZE", 4)
    monkeypatch.setattr(incremental, "GROUP_CHUNKS", 10)
    redo = _manager(folder, chunk_size=400, chunk_overlap=0)
    real_begin = redo.vector_store.begin_index
    with monkeypatch.context() as patch:
        def begin_and_stop(index_name):
            provisional = real_begin(index_name)
            _stop_after(patch, provisional, 4, KeyboardInterrupt())
            return provisional

        patch.setattr(redo.vector_store, "begin_index", begin_and_stop)
        with pytest.raises(KeyboardInterrupt):
            redo.index_documents()

    manager = _new_manager()
    [entry] = manager.list_indexes()
    assert entry["info"] == info_before, "l'indice vecchio è intatto"
    assert sorted(manager.vector_store.collection.get()["ids"]) == ids_before
    assert manager.search("parola"), "e si interroga"
    [item] = manager.list_interrupted()
    assert index_info.format_params(item["info"]) == "400/0", "la ripresa usa i parametri di quando è cominciata"

    assert manager.resume_index(item["name"])["status"] == "done"
    manager = _new_manager()
    [entry] = manager.list_indexes()
    assert index_info.format_params(entry["info"]) == "400/0" and entry["document_count"] == 9
    assert _stored(manager.vector_store.collection) == _rebuilt(folder, tmp_path, monkeypatch, 400, 0)[0]
    assert _all_collections(manager) == [name]


def test_indicizzazione_fermata_da_un_errore_non_butta_il_lavoro(tmp_path, monkeypatch):
    folder, name = _interrupted_first_indexing(tmp_path, monkeypatch, error=RuntimeError("disco pieno (finto)"))
    manager = _new_manager()
    [item] = manager.list_interrupted()
    assert item["info"]["files_done"] >= 2
    already = len(_encoded())
    assert manager.resume_index(item["name"])["status"] == "done"
    resumed = len(_encoded()) - already
    rebuilt, stats = _rebuilt(folder, tmp_path, monkeypatch)
    assert _stored(_new_manager().vector_store.collection) == rebuilt
    assert 0 < resumed < stats["chunk_count"]


def test_se_i_parametri_non_sono_piu_quelli_non_si_riprende(tmp_path, monkeypatch):
    folder, name = _interrupted_first_indexing(tmp_path, monkeypatch)
    manager = _new_manager()
    [item] = manager.list_interrupted()
    count = item["chunk_count"]

    # (v1.19.0 — la cartella diventata un vault Obsidian non è più un motivo:
    # valgono le esclusioni registrate. Vedi tests/test_kb_exclusions.py.)

    # il modello degli embedding è cambiato
    with monkeypatch.context() as patch:
        patch.setattr(embeddings, "EMBEDDING_MODEL_TAG", "modello/nuovo-finto")
        manager = _new_manager()
        [item] = manager.list_interrupted()
        assert item["stale"] is True
        result = manager.resume_index(item["name"])
        assert result["status"] == "refused" and "nuovo-finto" in result["message"]
        assert "non si può riprendere" in result["message"]
        assert manager.vector_store.client.get_collection(item["name"]).count() == count, "non ha scritto niente"

    # la cartella non si vede
    manager = _new_manager()
    folder.rename(tmp_path / "Disco_Staccato")
    result = manager.resume_index(item["name"])
    assert result["status"] == "missing" and "non riprendo" in result["message"]
    assert [i["name"] for i in manager.list_interrupted()] == [item["name"]]


def test_butta_via_toglie_solo_la_provvisoria(tmp_path, monkeypatch):
    other, other_name = _index(_folder(tmp_path, "Altro", notes=2))
    other_before = _stored(other.vector_store.collection)
    folder, name = _interrupted_first_indexing(tmp_path, monkeypatch)
    manager = _new_manager()
    [item] = manager.list_interrupted()

    assert manager.discard_interrupted(other_name) is False, "un indice non si butta da qui"
    assert manager.discard_interrupted(item["name"]) is True
    manager = _new_manager()
    assert manager.list_interrupted() == [] and _all_collections(manager) == [other_name]
    assert _stored(manager.vector_store.collection) == other_before
    assert manager.resume_index(item["name"])["status"] == "error"


def test_indicizzare_di_nuovo_la_stessa_sorgente_riparte_da_capo(tmp_path, monkeypatch):
    folder, name = _interrupted_first_indexing(tmp_path, monkeypatch)
    manager = _manager(folder)
    already = len(_encoded())
    assert manager.index_documents()
    assert len(_encoded()) - already == manager.get_stats()["chunk_count"], "tutto ricalcolato"
    assert manager.list_interrupted() == []


def test_due_schede_una_non_tocca_la_provvisoria_dell_altra_che_lavora(tmp_path, monkeypatch):
    from rag import KnowledgeBaseManager

    folder = _folder(tmp_path, "Vault_Finto", notes=6)
    monkeypatch.setattr("rag.vector_store.EMBED_BATCH_SIZE", 4)
    monkeypatch.setattr(incremental, "GROUP_CHUNKS", 10)
    working_tab = _manager(folder)
    name = index_info.collection_name("local", str(folder.resolve()))
    seen = []

    def other_tab_looks(status, fraction):
        if "Embedding" not in status or seen:
            return
        # un'altra scheda del browser, aperta mentre questa lavora
        other = KnowledgeBaseManager()
        [item] = other.list_interrupted()
        seen.append(item["working"])
        assert item["mine"] is False, "per l'altra scheda è il lavoro di un'altra"
        # per la scheda che lavora, invece, è il suo (serve quando un clic la interrompe)
        assert working_tab.list_interrupted()[0]["mine"] is True
        assert other.vector_store.wait_until_idle(item["name"], timeout=0.3) is False
        assert name + ".tmp" in _all_collections(other), "non la butta all'avvio"
        assert other.resume_index(item["name"])["status"] == "busy"
        assert other.discard_interrupted(item["name"]) is False
        again = _manager(folder)
        assert again.index_documents() is False, "e non ci scrive sopra"
        assert name + ".tmp" in _all_collections(other)

    assert working_tab.index_documents(progress_callback=other_tab_looks)
    assert seen == [True]
    assert working_tab.vector_store.wait_until_idle(name + ".tmp", timeout=0.3) is True
    manager = _new_manager()
    assert manager.list_interrupted() == [] and len(manager.list_indexes()) == 1
    assert not manager.vector_store.is_working(name + ".tmp")

    # lo stesso per «Aggiorna»: due schede non scrivono insieme nello stesso indice
    _note(folder, "nuova.md")
    busy = []

    def other_tab_updates(status, fraction):
        if "Embedding" in status and not busy:
            busy.append(KnowledgeBaseManager().update_index(name)["status"])

    assert manager.update_index(name, progress_callback=other_tab_updates)["status"] == "done"
    assert busy == ["busy"]


def test_all_avvio_una_provvisoria_non_a_gruppi_si_toglie_ancora(tmp_path):
    # quella di una wiki, o rimasta da una 1.17.0: non ha i dati per riprendere
    manager, name = _index(_folder(tmp_path, "Vault_Finto", notes=2))
    leftover = manager.vector_store.begin_index(name)
    leftover.add(ids=["x"], documents=["un pezzo"], embeddings=[[1.0, 1.0, 1.0, 1.0]])
    assert name + ".tmp" in _all_collections(manager)
    manager = _new_manager()
    assert _all_collections(manager) == [name] and manager.list_interrupted() == []


# ============================================================================
# 7. I dati dell'indice dopo un aggiornamento
# ============================================================================

def test_i_dati_dell_indice_dopo_un_aggiornamento(tmp_path, monkeypatch):
    # chunk da 400: più lunghi del limite del modello finto (300 caratteri)
    folder = _folder(tmp_path, "Vault_Finto", notes=6, size=2000)
    manager, name = _index(folder, chunk_size=400, chunk_overlap=0)
    store = manager.vector_store
    info = store.read_info(name)
    assert info["over_limit"] > 0 and info["token_limit"] == FAKE_LIMIT
    assert info["seconds_chunks"] == info["chunks"] == manager.get_stats()["chunk_count"]
    # un tempo misurato «vero», per vedere che cosa gli succede
    assert store.write_info(store.open_index(name), {**info, "seconds": 50.0})
    info = store.read_info(name)

    # pochi chunk ricalcolati: documenti, chunk, oltre il limite e data si
    # ricalcolano; i secondi no (troppo pochi chunk per fidarsi della misura)
    (folder / "nota_5.md").unlink()
    _note(folder, "corta.md", words=20)
    result = manager.update_index(name)
    assert result["status"] == "done" and 0 < result["computed"] < index_info.MIN_CHUNKS_FOR_TIMING
    after = _new_manager().vector_store.read_info(name)
    rebuilt, rebuilt_stats = _rebuilt(folder, tmp_path, monkeypatch, 400, 0)
    assert after["documents"] == 6 and after["chunks"] == len(rebuilt) != info["chunks"]
    assert after["over_limit"] == rebuilt_stats["index"]["over_limit"] < info["over_limit"]
    assert after["at"] > info["at"]
    assert (after["seconds"], after["seconds_chunks"]) == (50.0, info["seconds_chunks"])
    assert index_info.seconds_per_chunk(after, 400) == pytest.approx(index_info.seconds_per_chunk(info, 400))
    assert after["last_update"] == result["summary"]
    for key in ("source", "key", "name", "kind", "chunk_size", "chunk_overlap", "extensions", "exclusions", "recursive"):
        assert after[key] == info[key], key

    # tanti chunk ricalcolati: i secondi sono quelli, e solo dei chunk ricalcolati
    for i in range(3):
        _note(folder, f"nota_{i}.md", words=300, word=f"lunga{i}x")
    result = manager.update_index(name)
    assert result["computed"] >= index_info.MIN_CHUNKS_FOR_TIMING
    last = _new_manager().vector_store.read_info(name)
    assert last["seconds_chunks"] == result["computed"] < last["chunks"]
    assert last["seconds"] != 50.0
    assert last["over_limit"] == _rebuilt(folder, tmp_path, monkeypatch, 400, 0)[1]["index"]["over_limit"]

    # senza cambiamenti i dati non si toccano
    assert manager.update_index(name)["status"] == "nothing"
    assert _new_manager().vector_store.read_info(name) == last


def test_un_indice_della_1_17_0_tiene_la_sua_misura_dei_secondi(tmp_path, monkeypatch):
    folder = _folder(tmp_path, "Vault_Finto", notes=5, size=2000)
    manager, name, _ = _index_as_1_17_0(folder, monkeypatch)
    store = manager.vector_store
    info = store.read_info(name)
    assert "seconds_chunks" not in info
    assert store.write_info(store.open_index(name), {**info, "seconds": 30.0})
    per_chunk = index_info.seconds_per_chunk(store.read_info(name), 200)
    assert per_chunk == pytest.approx(30.0 / info["chunks"])

    (folder / "nota_4.md").unlink()
    assert manager.update_index(name)["status"] == "done"
    after = store.read_info(name)
    assert after["chunks"] < info["chunks"]
    # i 30 secondi erano dei chunk di allora: la stima non si sballa
    assert (after["seconds"], after["seconds_chunks"]) == (30.0, info["chunks"])
    assert index_info.seconds_per_chunk(after, 200) == pytest.approx(per_chunk)


def test_un_altra_sorgente_resta_intatta(tmp_path):
    other, other_name = _index(_folder(tmp_path, "Altro", notes=3))
    other_before = other.vector_store.collection.get(include=["documents", "metadatas", "embeddings"])
    other_info = other.get_stats()["index"]
    folder = _folder(tmp_path, "Vault_Finto", notes=3)
    manager, name = _index(folder)
    _note(folder, "nuova.md")
    _note(folder, "nota_0.md", word="cambiata")
    (folder / "nota_1.md").unlink()
    assert manager.update_index(name)["status"] == "done"

    manager = _new_manager()
    assert manager.active_index()["name"] == name, "l'indice in uso resta quello"
    manager.use_index(other_name)
    after = manager.vector_store.collection.get(include=["documents", "metadatas", "embeddings"])
    assert after["ids"] == other_before["ids"] and after["documents"] == other_before["documents"]
    assert after["metadatas"] == other_before["metadatas"]
    assert [list(v) for v in after["embeddings"]] == [list(v) for v in other_before["embeddings"]]
    assert manager.get_stats()["index"] == other_info


# ============================================================================
# 3. Sapere quali file ci sono nell'indice · 6. i gruppi · i testi
# ============================================================================

def test_l_elenco_dei_file_si_legge_dai_metadati_a_pagine(tmp_path, monkeypatch):
    folder = _folder(tmp_path, "Vault_Finto", notes=5)
    manager, _ = _index(folder)
    collection = manager.vector_store.collection
    monkeypatch.setattr(incremental, "SCAN_PAGE", 7)
    calls, seen = [], []
    real_get = collection.get

    def spy_get(**kwargs):
        calls.append(kwargs)
        return real_get(**kwargs)

    monkeypatch.setattr(collection, "get", spy_get)
    files, without_data, total = incremental.scan_index(collection, lambda done, all_: seen.append((done, all_)))
    assert without_data == 0 and total == collection.count() and len(files) == 5
    assert len(calls) == -(-total // 7) and all(c["include"] == ["metadatas"] for c in calls), "mai testi né vettori"
    assert seen[-1] == (total, total)
    for rel, item in files.items():
        path = folder / rel
        assert not item.half and item.count == next(iter(item.expected))
        assert item.stats == {(path.stat().st_size, path.stat().st_mtime_ns)} and item.file_hash == _hash(path)


def test_si_scrive_a_gruppi_di_file_con_i_chunk_ordinati_per_lunghezza(tmp_path, monkeypatch):
    folder = _folder(tmp_path, "Vault_Finto", notes=6, size=1500)
    monkeypatch.setattr("rag.vector_store.EMBED_BATCH_SIZE", 4)
    monkeypatch.setattr(incremental, "GROUP_CHUNKS", 24)
    manager = _manager(folder)
    real_begin = manager.vector_store.begin_index
    real_groups = incremental._groups
    blocks, progress, groups = [], [], []

    def spy_groups(documents, chunks, size):
        for group in real_groups(documents, chunks, size):
            groups.append([d.metadata["rel_path"] for d in group])
            yield group

    def spy_begin(name):
        provisional = real_begin(name)
        real_add = provisional.add
        real_modify = provisional.modify

        def spy_add(**kwargs):
            blocks.append([(m["rel_path"], len(t)) for m, t in zip(kwargs["metadatas"], kwargs["documents"])])
            real_add(**kwargs)

        def spy_modify(**kwargs):
            done = (kwargs.get("metadata") or {}).get("index_files_done")
            if done is not None:
                progress.append(done)
            real_modify(**kwargs)

        monkeypatch.setattr(provisional, "add", spy_add)
        monkeypatch.setattr(provisional, "modify", spy_modify)
        return provisional

    monkeypatch.setattr(incremental, "_groups", spy_groups)
    monkeypatch.setattr(manager.vector_store, "begin_index", spy_begin)
    assert manager.index_documents()
    assert all(len(b) <= 4 for b in blocks)
    # a che punto si è lo si registra a ogni blocco scritto: i file finiti crescono fino a tutti
    assert len(progress) >= len(blocks) and progress[0] == 0 and progress == sorted(progress)
    assert progress[-1] == 6 and len(set(progress)) >= 3
    # un file sta in un gruppo solo, e i gruppi hanno circa GROUP_CHUNKS chunk
    assert len(groups) >= 2 and sorted(sum(groups, [])) == [f"nota_{i}.md" for i in range(6)]
    written = [pair for block in blocks for pair in block]
    for files in groups:
        mine = [pair for pair in written if pair[0] in files]
        assert len(mine) <= 24 or len(files) == 1
        # dentro il gruppo i chunk vanno dal più lungo al più corto
        lengths = [length for _, length in mine]
        assert lengths == sorted(lengths, reverse=True)
    # e i gruppi si scrivono uno dopo l'altro: prima tutto il primo, poi il secondo
    order = [next(i for i, files in enumerate(groups) if rel in files) for rel, _ in written]
    assert order == sorted(order)


def test_un_file_rimasto_a_meta_si_completa_senza_rifare_i_chunk_che_ci_sono(tmp_path, monkeypatch):
    # gruppi grandi: quando si interrompe quasi tutti i file sono a metà, come
    # nella prova vera su Ferrolago (224 chunk scritti su 392, nessun file intero)
    folder = _folder(tmp_path, "Vault_Finto", notes=8)
    monkeypatch.setattr("rag.vector_store.EMBED_BATCH_SIZE", 4)
    manager = _manager(folder)
    real_begin = manager.vector_store.begin_index
    with monkeypatch.context() as patch:
        def begin_and_stop(index_name):
            provisional = real_begin(index_name)
            _stop_after(patch, provisional, 7, KeyboardInterrupt())
            return provisional

        patch.setattr(manager.vector_store, "begin_index", begin_and_stop)
        with pytest.raises(KeyboardInterrupt):
            manager.index_documents()

    manager = _new_manager()
    [item] = manager.list_interrupted()
    assert item["chunk_count"] == 28
    provisional = manager.vector_store.open_index(item["name"])
    files, _, _ = incremental.scan_index(provisional)
    halves = sorted(rel for rel, f in files.items() if f.half)
    assert len(halves) >= 4, "quasi tutti i file sono a metà"
    saved = set(provisional.get(include=["documents"])["documents"])
    ids_saved = set(provisional.get()["ids"])

    # uno dei file a metà cambia nel frattempo: quello si rifà da capo
    _note(folder, halves[0], words=130, word="cambiata")
    lost = _texts_of(provisional, halves[0])
    already = len(_encoded())
    plans = []
    result = manager.resume_index(item["name"], plan_callback=lambda *a: plans.append(a))
    assert result["status"] == "done"
    encoded = _encoded()[already:]

    manager = _new_manager()
    collection = manager.vector_store.collection
    rebuilt, stats = _rebuilt(folder, tmp_path, monkeypatch)
    assert _stored(collection) == rebuilt
    # i chunk già scritti non si ricalcolano (tranne quelli del file cambiato, buttati)
    assert not set(encoded) & (saved - lost)
    assert len(encoded) == stats["chunk_count"] - (len(saved) - len(lost))
    assert plans[0][1] == len(encoded), "la stima è sui chunk che mancano davvero"
    # e sono proprio quelli di prima, non riscritti
    kept_ids = ids_saved & set(collection.get()["ids"])
    assert len(kept_ids) >= len(saved) - len(lost)


def test_i_testi_del_riepilogo():
    counts = {"new": 3, "changed": 2, "removed": 1, "unchanged": 2894, "touched": 0, "half": 0}
    assert index_info.update_summary(counts, 41, 6.2) == (
        "3 nuovi, 2 cambiati, 1 tolto, 2.894 invariati · 41 chunk ricalcolati in 6 s")
    one = {"new": 1, "changed": 1, "removed": 2, "unchanged": 1, "touched": 1, "half": 2}
    assert index_info.update_summary(one, 1, 125, reused=3) == (
        "1 nuovo, 1 cambiato, 2 tolti, 1 invariato, 1 toccato senza cambiare, "
        "2 rimasti a metà e completati · 1 chunk ricalcolato in 2 min 05 s, 3 riusati da file uguali")
    assert index_info.update_summary({"removed": 1, "unchanged": 5}, 0, 0.2) == (
        "0 nuovi, 0 cambiati, 1 tolto, 5 invariati · nessun chunk ricalcolato")
    assert index_info.nothing_to_update_text(2929) == "Niente da aggiornare: 2.929 file invariati"
    assert index_info.nothing_to_update_text(1) == "Niente da aggiornare: 1 file invariato"
    item = {"info": {"source": "/v/DeepAiUG_Smart_Chat", "name": "DeepAiUG_Smart_Chat",
                     "files_done": 1240, "files_total": 2929}}
    assert index_info.interrupted_text(item) == (
        "Indicizzazione di «DeepAiUG_Smart_Chat» interrotta: 1.240 file su 2.929")
    assert index_info.format_seconds(0.2) == "meno di 1 s" and index_info.format_seconds(3725) == "1 h 02 min"


def test_get_files_to_update_non_c_e_piu():
    # guardava solo la data e nessuno la chiamava: il confronto vero è in rag/incremental.py
    import rag.vault

    assert not hasattr(rag.vault, "get_files_to_update")


# ============================================================================
# 8. Il pannello
# ============================================================================

from tests.test_kb_index_visible import _app, _sidebar_text  # noqa: E402
from tests.test_kb_more_indexes import _click, _menu  # noqa: E402


UPDATE_KEY = "kb_index_update"


def _buttons(at):
    return [b.label for b in at.sidebar.button]


def _update_button(at):
    # nella barra laterale «🔄 Aggiorna» c'è anche per l'elenco dei modelli: quello dell'indice si prende per chiave
    return next((b for b in at.sidebar.button if b.key == UPDATE_KEY), None)


def _click_update(at):
    button = _update_button(at)
    assert button is not None and button.label == "🔄 Aggiorna"
    button.click().run()
    assert not at.exception, at.exception


def _errors(at):
    return "\n".join(e.value for e in at.sidebar.error)


def test_nel_pannello_aggiorna_e_il_pulsante_principale_e_non_chiede_conferma(monkeypatch, tmp_path):
    folder = _folder(tmp_path, "Vault_A", notes=3)
    _index(folder)
    _restart()
    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)

    keys = [b.key for b in at.sidebar.button]
    assert keys.index(UPDATE_KEY) < keys.index("kb_index_rebuild") < keys.index("kb_index_delete")
    labels = _buttons(at)
    assert "♻️ Rifai" in labels and "🔄 Rifai" not in labels, "i due pulsanti non hanno la stessa icona"
    update = _update_button(at)
    assert update.proto.type == "primary", "il pulsante principale"
    assert "parametri registrati con l'indice (chunk 200/50)" in update.help
    assert "non i cursori" in update.help and "senza conferma" in update.help.replace("\n", " ")

    # niente è cambiato: lo dice, in un attimo, senza barra e senza toccare l'indice
    info_before = at.session_state["kb_manager"].active_index()["info"]
    _click_update(at)
    assert any("Niente da aggiornare: 3 file invariati" in s.value for s in at.sidebar.success)
    assert at.session_state["kb_manager"].active_index()["info"] == info_before

    # una nota cambia, una arriva, una se ne va: parte subito, senza conferma
    _note(folder, "nota_0.md", word="cambiata")
    _note(folder, "nuova.md", word="novita")
    (folder / "nota_2.md").unlink()
    _click_update(at)
    text = _sidebar_text(at)
    assert "Indice di «Vault_A» aggiornato: 1 nuovo, 1 cambiato, 1 tolto, 1 invariato · " in text
    assert "chunk ricalcolati in " in text
    assert not any(b.startswith("✅") for b in _buttons(at)), "nessuna conferma"
    entry = at.session_state["kb_manager"].active_index()
    assert entry["document_count"] == 3
    # il riepilogo resta visibile anche ai giri dopo, e dopo un riavvio
    at.run()
    assert "Ultimo aggiornamento: 1 nuovo, 1 cambiato, 1 tolto, 1 invariato · " in _sidebar_text(at)
    assert "aggiornato:" not in _sidebar_text(at)
    _restart()
    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    assert "Ultimo aggiornamento: 1 nuovo, 1 cambiato, 1 tolto, 1 invariato · " in _sidebar_text(at)


def test_nel_pannello_all_avvio_e_aprendo_una_conversazione_non_si_aggiorna_da_soli(monkeypatch, tmp_path):
    from tests.test_kb_index_visible import _open_conversation, _saved_conversation

    folder = _folder(tmp_path, "Vault_A", notes=3)
    _index(folder)
    _note(folder, "nuova.md", word="novita")
    _restart()
    already = len(_encoded())
    at, conv_dir = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    _saved_conversation(conv_dir, folder)
    at.run()
    _open_conversation(at, "20261206_100000")
    assert len(_encoded()) == already
    assert at.session_state["kb_manager"].active_index()["document_count"] == 3, "lo decide chi usa l'app"


def test_nel_pannello_per_una_wiki_aggiorna_non_c_e_e_l_aiuto_lo_dice(monkeypatch, tmp_path):
    from rag import KnowledgeBaseManager, MediaWikiAdapter, TextChunker
    from rag.models import Document

    adapter = MediaWikiAdapter({"url": "https://wiki.example.com", "api_path": "/w/api.php"})
    pages = [Document(f"mediawiki://https://wiki.example.com/wiki/Pagina_{i}", "testo della pagina " * 40)
             for i in range(3)]
    monkeypatch.setattr(adapter, "load_documents", lambda *a, **k: pages)
    manager = KnowledgeBaseManager()
    manager.set_chunker(TextChunker(chunk_size=200, chunk_overlap=50))
    manager.set_adapter(adapter)
    assert manager.index_documents()
    _restart()

    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    assert _update_button(at) is None
    redo = next(b for b in at.sidebar.button if b.label == "♻️ Rifai")
    assert "Per le wiki «Aggiorna» non c'è" in redo.help


def test_nel_pannello_un_indice_senza_dati_per_file_propone_rifai(monkeypatch, tmp_path):
    folder = _legacy_collection(tmp_path, with_source=True)
    for i in range(4):
        _note(folder, f"nota_{i}.md")
    _restart()
    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    count = at.session_state["kb_manager"].get_stats()["chunk_count"]

    _click_update(at)
    assert any("va rifatto una volta" in i.value for i in at.sidebar.info)
    # propone «Rifai», con la stima; senza conferma non si rifà niente
    warning = next(w.value for w in at.sidebar.warning if "Rifaccio l'indice" in w.value)
    assert "«Vault_Vecchio»" in warning and "circa " in warning
    assert "✅ Rifai" in _buttons(at)
    assert at.session_state["kb_manager"].get_stats()["chunk_count"] == count

    _click(at, "✅ Rifai")
    entry = at.session_state["kb_manager"].active_index()
    assert entry["document_count"] == 4 and index_info.format_params(entry["info"]) == "1200/200"
    # da qui in poi si aggiorna
    _click_update(at)
    assert any("Niente da aggiornare: 4 file invariati" in s.value for s in at.sidebar.success)


def test_nel_pannello_se_la_cartella_non_si_vede_non_toglie_niente(monkeypatch, tmp_path):
    folder = _folder(tmp_path, "Vault_A", notes=3)
    _index(folder)
    _restart()
    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    folder.rename(tmp_path / "Disco_Staccato")
    _click_update(at)
    assert any("non si vede" in w.value and "Non ho tolto niente" in w.value for w in at.sidebar.warning)
    assert at.session_state["kb_manager"].active_index()["chunk_count"] > 0


def test_nel_pannello_se_piu_della_meta_e_sparita_chiede_conferma(monkeypatch, tmp_path):
    folder = _folder(tmp_path, "Vault_A", notes=4)
    _index(folder)
    _restart()
    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    count = at.session_state["kb_manager"].get_stats()["chunk_count"]
    for i in (0, 1, 2):
        (folder / f"nota_{i}.md").unlink()

    _click_update(at)
    assert any("3 file su 4" in w.value and "Li tolgo dall'indice?" in w.value for w in at.sidebar.warning)
    assert at.session_state["kb_manager"].get_stats()["chunk_count"] == count
    _click(at, "❌ Annulla")
    assert at.session_state["kb_manager"].get_stats()["chunk_count"] == count
    # (AppTest somma il giro interrotto da st.rerun e quello nuovo, e in un contenitore
    # tiene quello che il giro interrotto aveva disegnato in più; il browser lo toglie.
    # Un giro pulito dà la pagina com'è.)
    at.run()
    assert "✅ Toglili e aggiorna" not in _buttons(at)

    _click_update(at)
    _click(at, "✅ Toglili e aggiorna")
    entry = at.session_state["kb_manager"].active_index()
    assert entry["document_count"] == 1 and entry["chunk_count"] < count
    assert "0 nuovi, 0 cambiati, 3 tolti, 1 invariato" in _sidebar_text(at)


def test_nel_pannello_un_indicizzazione_interrotta_si_riprende_o_si_butta(monkeypatch, tmp_path):
    other, other_name = _index(_folder(tmp_path, "Altro", notes=2))
    with monkeypatch.context() as patch:
        folder, name = _interrupted_first_indexing(tmp_path, patch, good_calls=9)
    _restart()

    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    manager = at.session_state["kb_manager"]
    [item] = manager.list_interrupted()
    done = item["info"]["files_done"]
    warning = next(w.value for w in at.sidebar.warning if "interrotta" in w.value)
    assert f"Indicizzazione di «Vault_Finto» interrotta: {done} file su 8" in warning
    assert "Quello che era già scritto è salvato" in warning
    assert {"▶️ Riprendi", "🗑️ Butta via"} <= set(_buttons(at))
    assert len(manager.list_indexes()) == 1, "non riprende da sola, e l'altro indice è in uso"

    already = len(_encoded())
    _click(at, "▶️ Riprendi")
    manager = at.session_state["kb_manager"]
    assert manager.list_interrupted() == []
    entry = manager.active_index()
    assert index_info.entry_name(entry) == "Vault_Finto" and entry["document_count"] == 8
    assert 0 < len(_encoded()) - already < entry["chunk_count"], "solo i chunk che mancavano"
    assert "Indicizzazione ripresa e completata: 8 documenti | " in _sidebar_text(at)
    assert "▶️ Riprendi" not in _buttons(at)

    # «Butta via»
    with monkeypatch.context() as patch:
        folder_b, name_b = _interrupted_first_indexing(tmp_path, patch, good_calls=9, name="Vault_B")
    at.run()
    assert any("«Vault_B» interrotta" in w.value for w in at.sidebar.warning)
    _click(at, "🗑️ Butta via")
    manager = at.session_state["kb_manager"]
    assert manager.list_interrupted() == [] and len(manager.list_indexes()) == 2
    assert "Indicizzazione a metà di «Vault_B» buttata via" in _sidebar_text(at)


def test_nel_pannello_un_aggiornamento_rimasto_a_meta_si_vede(monkeypatch, tmp_path):
    folder = _folder(tmp_path, "Vault_A", notes=3)
    manager, name = _index(folder)
    store = manager.vector_store
    assert store.write_info(store.open_index(name), {**store.read_info(name), "updating": 1})
    _restart()
    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    assert "L'ultimo aggiornamento è rimasto a metà" in _sidebar_text(at)
    _click_update(at)
    assert "L'ultimo aggiornamento è rimasto a metà" not in _sidebar_text(at)
    assert "updating" not in at.session_state["kb_manager"].active_index()["info"]


def test_nel_pannello_un_clic_durante_l_indicizzazione_aspetta_e_propone_riprendi(monkeypatch, tmp_path):
    # Streamlit fa ripartire subito la pagina, mentre il lavoro di prima sta
    # ancora finendo il blocco: il pannello lo aspetta e poi propone «Riprendi»
    import threading

    from rag import vector_store

    with monkeypatch.context() as patch:
        folder, name = _interrupted_first_indexing(tmp_path, patch, good_calls=9)
    _restart()
    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    store = at.session_state["kb_manager"].vector_store
    key = (store.persist_path, name + ".tmp")

    # il lavoro di prima di QUESTA scheda, che smette dopo mezzo secondo
    vector_store._working[key] = id(store)
    threading.Timer(0.5, lambda: vector_store._working.pop(key, None)).start()
    at.run()
    assert not at.exception, at.exception
    assert any("«Vault_Finto» interrotta" in w.value for w in at.sidebar.warning)
    assert "▶️ Riprendi" in _buttons(at)

    # se è un'altra scheda a lavorare non si aspetta: lo si dice, senza pulsanti
    vector_store._working[key] = -1
    try:
        at.run()
        assert any("in corso in un'altra scheda" in i.value for i in at.sidebar.info)
        assert "▶️ Riprendi" not in _buttons(at) and "🗑️ Butta via" not in _buttons(at)
    finally:
        vector_store._working.pop(key, None)
