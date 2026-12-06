# tests/test_kb_more_indexes.py
# DeepAiUG v1.17.0 — giro 12: più indici insieme, e il menu degli indici già fatti.
# ============================================================================
# Fino alla 1.16.3 la raccolta era una sola (wiki_knowledge_base): indicizzare
# una sorgente cancellava quella di prima. Qui: ogni sorgente ha la sua
# raccolta con un nome stabile, gli indici convivono, la raccolta di prima si
# adotta, un indice si rifà in una raccolta provvisoria senza perdere quello
# vecchio, ogni chunk di cartelle e vault porta i dati del suo file, e il
# pannello propone gli indici in un menu.
# Modello FINTO (vettori a 4 dimensioni), ChromaDB vero in cartelle temporanee
# (tests/conftest.py), documenti inventati, niente rete.
# ============================================================================

import json
import os
from datetime import datetime
from pathlib import Path

import pytest

from rag import embeddings, index_info
from tests.test_kb_index_visible import (  # noqa: F401 - fake_model è una fixture autouse
    FakeHelper,
    _app,
    _folder,
    _manager,
    _open_conversation,
    _restart,
    _saved_conversation,
    _sidebar_text,
    fake_model,
)


def _new_manager():
    """Un manager nuovo sullo stesso disco, come dopo un riavvio dell'app."""
    from rag import KnowledgeBaseManager

    _restart()
    return KnowledgeBaseManager()


def _names(manager):
    return [index_info.entry_name(e) for e in manager.list_indexes()]


def _sources_found(manager, query="parola", top_k=50):
    return {Path(r["metadata"]["source"]).parent.name for r in manager.search(query, top_k)}


def _all_collections(manager):
    return sorted(c.name for c in manager.vector_store.client.list_collections())


def _legacy_collection(tmp_path, with_source, notes=4, per_note=3):
    """La raccolta unica com'era fino alla 1.16.3: wiki_knowledge_base."""
    from rag.models import Chunk, Document
    from rag.vector_store import COLLECTION_NAME, SimpleVectorStore

    folder = tmp_path / "Vault_Vecchio"
    folder.mkdir(exist_ok=True)
    store = SimpleVectorStore()
    docs = [Document(str(folder / f"nota_{i}.md"), "testo") for i in range(notes)]
    chunks = [Chunk(f"pezzo vecchio {i} {j}", docs[i], j, 0, 9) for i in range(notes) for j in range(per_note)]
    assert store.add_chunks(chunks) == notes * per_note
    assert store.collection.name == COLLECTION_NAME == "wiki_knowledge_base"
    if with_source:
        # i dati che scriveva la 1.16.3 (niente chiave, nome, estensioni...)
        assert store.set_index_info({
            "source": str(folder), "source_type": "local", "documents": notes,
            "chunks": notes * per_note, "chunk_size": 2000, "chunk_overlap": 200,
            "at": "2026-12-05T16:38:00", "over_limit": 0, "token_limit": 512, "seconds": 3.0,
        })
    return folder


# ============================================================================
# 1. Un indice per sorgente: i nomi delle raccolte
# ============================================================================

def test_il_nome_della_raccolta_e_stabile_e_diverso_per_sorgenti_diverse(tmp_path, monkeypatch):
    folder = tmp_path / "Il mio Vàult"
    folder.mkdir()
    other = tmp_path / "Altro"
    other.mkdir()

    def name(path):
        return index_info.collection_name("local", index_info.source_key("local", path))

    base = name(str(folder))
    assert base == name(str(folder)), "stabile"
    assert base != name(str(other)), "diverso per sorgenti diverse"

    # la stessa cartella scritta in altri modi: barra finale, percorso relativo, ~
    assert name(str(folder) + "/") == base
    monkeypatch.chdir(tmp_path)
    assert name("Il mio Vàult") == base
    assert name("./Altro/../Il mio Vàult/") == base
    monkeypatch.setenv("HOME", str(tmp_path))
    assert name("~/Il mio Vàult") == base

    # le regole di ChromaDB 1.4.1: da 3 a 512 caratteri fra [a-zA-Z0-9._-],
    # una lettera o una cifra all'inizio e alla fine
    import re

    for candidate in (base, name("/"), name(str(tmp_path / ("x" * 300))), name(str(tmp_path / "---"))):
        assert re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{1,510}[a-zA-Z0-9]", candidate), candidate
        assert candidate.startswith("kb_local_") and len(candidate) < 64
    assert "il-mio-vault" in base, "leggibile per chi guarda dentro il database"


def test_il_nome_della_raccolta_di_una_wiki_non_porta_credenziali():
    key = index_info.source_key("mediawiki", "https://bot:segretissima@wiki.example.com/?token=abc123", "/w/api.php")
    assert key == "https://wiki.example.com|/w/api.php"
    name = index_info.collection_name("mediawiki", key)
    assert name.startswith("kb_mediawiki_wiki-example-com_")
    assert "segretissima" not in name + key and "abc123" not in name + key and "bot" not in key
    # lo stesso indirizzo con un altro percorso dell'API è un'altra sorgente; con o senza barra no
    assert index_info.source_key("mediawiki", "https://wiki.example.com/", "w/api.php") == key
    assert index_info.source_key("mediawiki", "https://wiki.example.com", "/api.php") != key
    # DokuWiki: l'indirizzo più i namespace
    docs = index_info.source_key("dokuwiki", "https://docs.example.com", namespaces=["b", "a"])
    assert docs == index_info.source_key("dokuwiki", "https://docs.example.com/", namespaces=["a", "b"])
    assert docs != index_info.source_key("dokuwiki", "https://docs.example.com", namespaces=[])
    assert index_info.collection_name("dokuwiki", docs) != index_info.collection_name("mediawiki", docs)


def test_due_sorgenti_non_si_toccano(tmp_path):
    a = _folder(tmp_path, "Vault_A", notes=3)
    b = _folder(tmp_path, "Vault_B", notes=5)

    manager_a = _manager(a)
    assert manager_a.index_documents()
    chunks_a = manager_a.get_stats()["chunk_count"]
    stored_a = manager_a.vector_store.collection.get(include=["documents"])

    manager_b = _manager(b, chunk_size=400, chunk_overlap=0)
    assert manager_b.index_documents()

    manager = _new_manager()
    assert _names(manager) == ["Vault_B", "Vault_A"], "tutti e due, dal più recente"
    by_name = {index_info.entry_name(e): e for e in manager.list_indexes()}
    assert by_name["Vault_A"]["document_count"] == 3 and by_name["Vault_A"]["chunk_count"] == chunks_a
    assert by_name["Vault_B"]["document_count"] == 5
    assert by_name["Vault_A"]["name"] != by_name["Vault_B"]["name"]
    assert index_info.format_params(by_name["Vault_A"]["info"]) == "200/50"
    assert index_info.format_params(by_name["Vault_B"]["info"]) == "400/0"

    # A è intatta e si interroga: la ricerca usa l'indice in uso, e solo quello
    assert manager.use_index(by_name["Vault_A"]["name"])
    assert manager.get_stats()["chunk_count"] == chunks_a
    assert _sources_found(manager) == {"Vault_A"}
    again = manager.vector_store.collection.get(include=["documents"])
    assert sorted(again["ids"]) == sorted(stored_a["ids"])
    assert sorted(again["documents"]) == sorted(stored_a["documents"])
    assert manager.use_index(by_name["Vault_B"]["name"])
    assert _sources_found(manager) == {"Vault_B"}
    context, sources = manager.get_context_for_prompt("parola", 5)
    assert context and all(s.startswith("nota_") for s in sources)


# ============================================================================
# 2. Il registro sono le raccolte · l'indice in uso è una preferenza
# ============================================================================

def test_i_dati_registrati_con_l_indice(tmp_path):
    folder = _folder(tmp_path, "Vault_Finto", notes=3)
    (folder / ".obsidian").mkdir()
    manager = _manager(folder)
    assert manager.index_documents()
    [entry] = _new_manager().list_indexes()
    info = entry["info"]
    assert entry["name"] == index_info.collection_name("local", str(folder.resolve()))
    assert info["key"] == info["source"] == str(folder.resolve())
    assert info["name"] == "Vault_Finto" and info["kind"] == "obsidian"
    assert info["extensions"] == [".md"] and info["recursive"] is True
    assert ".obsidian" in info["exclusions"] and "templates" in info["exclusions"]
    assert entry["embedding_model"] == embeddings.get_active_model_tag() and entry["stale"] is False
    assert "source_id" not in info
    assert index_info.entry_label(entry, now=datetime.now()) == (
        f"🟣 Vault_Finto · 3 doc · {entry['chunk_count']} chunk · {datetime.now():%d/%m}"
    )


def test_l_elenco_non_legge_i_chunk(tmp_path, monkeypatch):
    assert _manager(_folder(tmp_path, "Vault_A")).index_documents()
    assert _manager(_folder(tmp_path, "Vault_B")).index_documents()
    manager = _new_manager()

    from chromadb.api.models.Collection import Collection

    def boom(self, *args, **kwargs):
        raise AssertionError("l'elenco degli indici non deve leggere i chunk")

    monkeypatch.setattr(Collection, "get", boom)
    monkeypatch.setattr(Collection, "query", boom)
    monkeypatch.setattr(Collection, "peek", boom)
    assert len(manager.list_indexes()) == 2
    assert manager.get_stats()["document_count"] == 3
    assert manager.active_index() is not None


def test_l_indice_in_uso_si_ricorda_e_se_non_c_e_piu_vale_il_piu_recente(tmp_path):
    assert _manager(_folder(tmp_path, "Vault_A")).index_documents()
    assert _manager(_folder(tmp_path, "Vault_B")).index_documents()
    last = _manager(_folder(tmp_path, "Vault_C"))
    assert last.index_documents()
    preference = Path(last.vector_store.persist_path).parent / "active_index.json"

    # appena indicizzato, è lui in uso; e resta dopo un riavvio
    manager = _new_manager()
    assert index_info.entry_name(manager.active_index()) == "Vault_C"
    by_name = {index_info.entry_name(e): e["name"] for e in manager.list_indexes()}

    # ne scelgo un altro: si ricorda
    assert manager.use_index(by_name["Vault_A"])
    assert json.loads(preference.read_text(encoding="utf-8")) == {"active": by_name["Vault_A"]}
    assert index_info.entry_name(_new_manager().active_index()) == "Vault_A"

    # l'indice in uso non c'è più (cancellato a mano, o la preferenza è vecchia): il più recente
    preference.write_text(json.dumps({"active": "kb_local_sparito_000000000000"}), encoding="utf-8")
    assert index_info.entry_name(_new_manager().active_index()) == "Vault_C"
    # la preferenza manca, o è rovinata: il più recente
    preference.unlink()
    assert index_info.entry_name(_new_manager().active_index()) == "Vault_C"
    preference.write_text("{non è json", encoding="utf-8")
    assert index_info.entry_name(_new_manager().active_index()) == "Vault_C"
    # un nome che non esiste non si mette in uso
    manager = _new_manager()
    assert manager.use_index("kb_local_sparito_000000000000") is False
    assert index_info.entry_name(manager.active_index()) == "Vault_C"


def test_nessun_indice(tmp_path):
    manager = _new_manager()
    assert manager.list_indexes() == [] and manager.active_index() is None
    assert manager.is_indexed() is False
    assert manager.search("parola") == []
    stats = manager.get_stats()
    assert stats["chunk_count"] == 0 and stats["document_count"] == 0 and stats["index"] == {}
    # e non si crea nessuna raccolta vuota solo per aver aperto l'app
    assert _all_collections(manager) == []


# ============================================================================
# 3. La raccolta di oggi si adotta · il modello degli embedding
# ============================================================================

def test_adozione_di_wiki_knowledge_base_con_la_sorgente_registrata(tmp_path):
    folder = _legacy_collection(tmp_path, with_source=True)
    manager = _new_manager()

    [entry] = manager.list_indexes()
    assert entry["name"] == "wiki_knowledge_base" and entry["legacy"] is True
    assert index_info.entry_name(entry) == "Vault_Vecchio"
    assert entry["document_count"] == 4 and entry["chunk_count"] == 12
    assert index_info.entry_label(entry) == "📁 Vault_Vecchio · 4 doc · 12 chunk · 05/12"
    # ai dati della 1.16.3 si aggiungono, una volta, la chiave e il tipo di vault
    assert entry["info"]["key"] == str(folder.resolve()) and entry["info"]["kind"] == "folder"
    # è l'indice di quella sorgente, senza ricalcolare niente: si interroga subito
    assert manager.is_indexed() and len(manager.search("pezzo", 5)) == 5
    assert manager.find_folder_index(str(folder))["name"] == "wiki_knowledge_base"
    assert manager.find_folder_index(str(folder) + "/")["name"] == "wiki_knowledge_base"
    assert helper_batches() == [], "nessun embedding ricalcolato per adottarla"

    # rifacendola prende il nome nuovo, e non resta un doppione
    for i in range(4):
        (folder / f"nota_{i}.md").write_text(f"# Nota {i}\n\n" + "parola nuova " * 60, encoding="utf-8")
    redo = _manager(folder)
    assert redo.index_documents()
    [entry] = _new_manager().list_indexes()
    assert entry["name"] == index_info.collection_name("local", str(folder.resolve()))
    assert entry["legacy"] is False and "wiki_knowledge_base" not in _all_collections(redo)


def helper_batches():
    helper = embeddings.get_embeddings_helper()
    return list(getattr(helper, "batches", []))


def test_adozione_di_wiki_knowledge_base_senza_la_sorgente_registrata(tmp_path):
    _legacy_collection(tmp_path, with_source=False)
    other = _folder(tmp_path, "Vault_Nuovo", notes=2)
    manager = _new_manager()

    [entry] = manager.list_indexes()
    assert entry["name"] == "wiki_knowledge_base"
    assert index_info.entry_name(entry) == "indice precedente (sorgente non registrata)"
    assert entry["document_count"] == 4, "i documenti contati una volta dai chunk"
    assert index_info.entry_label(entry) == "📦 indice precedente (sorgente non registrata) · 4 doc · 12 chunk"
    # si può interrogare
    assert len(manager.search("pezzo", 3)) == 3

    # un'altra sorgente non lo tocca
    new = _manager(other)
    assert new.index_documents()
    manager = _new_manager()
    assert _names(manager) == ["Vault_Nuovo", "indice precedente (sorgente non registrata)"]
    # e si può cancellare, lui solo
    assert manager.delete_index("wiki_knowledge_base")
    assert _names(_new_manager()) == ["Vault_Nuovo"]


def test_un_altro_modello_degli_embedding_non_azzera_l_indice_e_lo_dice(tmp_path, monkeypatch):
    folder = _folder(tmp_path, "Vault_Finto", notes=3)
    first = _manager(folder)
    assert first.index_documents()
    chunk_count = first.get_stats()["chunk_count"]
    assert _manager(_folder(tmp_path, "Altro", notes=2)).index_documents()

    # cambio il modello: fino alla 1.16.3 la raccolta veniva cancellata in silenzio
    monkeypatch.setattr(embeddings, "EMBEDDING_MODEL_TAG", "modello/nuovo-finto")
    manager = _new_manager()
    entries = manager.list_indexes()
    assert len(entries) == 2 and all(e["stale"] for e in entries), "vale per ogni raccolta"
    by_name = {index_info.entry_name(e): e for e in entries}
    assert by_name["Vault_Finto"]["chunk_count"] == chunk_count, "i dati restano sul disco"
    assert index_info.entry_label(by_name["Vault_Finto"]).endswith("· da rifare")
    text = index_info.stale_text(by_name["Vault_Finto"], embeddings.get_active_model_tag())
    assert "è da rifare" in text and "nuovo-finto" in text

    # un indice da rifare non si interroga (i vettori sono di un altro modello)
    manager.use_index(by_name["Vault_Finto"]["name"])
    assert manager.get_stats()["stale"] is True
    assert manager.search("parola") == []

    # rifatto: torna buono; l'altro resta da rifare, e non è stato toccato
    redo = _manager(folder)
    assert redo.index_documents()
    by_name = {index_info.entry_name(e): e for e in _new_manager().list_indexes()}
    assert by_name["Vault_Finto"]["stale"] is False and by_name["Altro"]["stale"] is True
    assert redo.get_stats()["stale"] is False and redo.search("parola")


# ============================================================================
# 4. Rifare un indice senza perdere quello vecchio
# ============================================================================

def _flaky(manager, monkeypatch, error):
    """Dal secondo blocco di embedding in poi la provvisoria dà `error`."""
    calls = []
    real_begin = manager.vector_store.begin_index

    def flaky_begin(name):
        provisional = real_begin(name)
        real_add = provisional.add

        def flaky_add(**kwargs):
            calls.append(1)
            if len(calls) > 1:
                raise error
            real_add(**kwargs)

        monkeypatch.setattr(provisional, "add", flaky_add)
        return provisional

    monkeypatch.setattr("rag.vector_store.EMBED_BATCH_SIZE", 8)
    monkeypatch.setattr(manager.vector_store, "begin_index", flaky_begin)
    return calls


def test_rifacimento_che_da_errore_l_indice_vecchio_resta(tmp_path, monkeypatch):
    folder = _folder(tmp_path, "Vault_Finto", notes=4)
    first = _manager(folder)
    assert first.index_documents()
    before = first.vector_store.collection.get(include=["documents"])
    info_before = first.get_stats()["index"]

    redo = _manager(folder, chunk_size=400, chunk_overlap=0)
    calls = _flaky(redo, monkeypatch, RuntimeError("disco pieno (finto)"))
    assert redo.index_documents() is False and len(calls) == 2

    # l'indice vecchio è com'era. v1.18.0 — la provvisoria non si butta più:
    # i gruppi già scritti restano e si può riprendere (tests/test_kb_incremental.py)
    manager = _new_manager()
    [entry] = manager.list_indexes()
    assert entry["info"] == info_before
    after = manager.vector_store.collection.get(include=["documents"])
    assert sorted(after["ids"]) == sorted(before["ids"])
    assert [i["name"] for i in manager.list_interrupted()] == [entry["name"] + ".tmp"]
    assert _sources_found(manager) == {"Vault_Finto"}


def test_rifacimento_interrotto_l_indice_vecchio_resta_e_la_provvisoria_resta_per_riprendere(tmp_path, monkeypatch):
    folder = _folder(tmp_path, "Vault_Finto", notes=4)
    other = _manager(_folder(tmp_path, "Altro", notes=2))
    assert other.index_documents()
    first = _manager(folder)
    assert first.index_documents()
    before = sorted(first.vector_store.collection.get()["ids"])
    info_before = first.get_stats()["index"]

    # l'app viene chiusa a metà degli embedding
    redo = _manager(folder, chunk_size=400, chunk_overlap=0)
    _flaky(redo, monkeypatch, KeyboardInterrupt())
    with pytest.raises(KeyboardInterrupt):
        redo.index_documents()
    name = index_info.collection_name("local", str(folder.resolve()))
    assert name + ".tmp" in _all_collections(redo), "la provvisoria è rimasta a metà"

    # nel frattempo l'indice vecchio è in uso, e una scheda nuova non toglie la provvisoria
    from rag import KnowledgeBaseManager

    same_process = KnowledgeBaseManager()
    assert name + ".tmp" in _all_collections(same_process)
    assert len(same_process.list_indexes()) == 2, "la provvisoria non è un indice"

    # all'avvio successivo l'indice vecchio è intatto. v1.18.0 — la provvisoria
    # di un'indicizzazione a gruppi non si toglie più all'avvio: si può
    # riprendere, o buttare via (fino alla 1.17.0 si toglieva)
    manager = _new_manager()
    assert [i["name"] for i in manager.list_interrupted()] == [name + ".tmp"]
    assert manager.discard_interrupted(name + ".tmp")
    assert not any(n.endswith(".tmp") for n in _all_collections(manager))
    by_name = {index_info.entry_name(e): e for e in manager.list_indexes()}
    assert set(by_name) == {"Vault_Finto", "Altro"}
    assert by_name["Vault_Finto"]["info"] == info_before
    manager.use_index(name)
    assert sorted(manager.vector_store.collection.get()["ids"]) == before
    assert _sources_found(manager) == {"Vault_Finto"}


def test_una_provvisoria_completa_prende_il_suo_posto_al_riavvio(tmp_path):
    # l'app si ferma proprio durante lo scambio: la raccolta vecchia è già
    # tolta e la provvisoria, completa, non ha ancora il suo nome
    folder = _folder(tmp_path, "Vault_Finto", notes=2)
    manager = _manager(folder)
    assert manager.index_documents()
    name = manager.get_stats()["index_name"]
    chunk_count = manager.get_stats()["chunk_count"]
    manager.vector_store.collection.modify(name=name + ".tmp")

    manager = _new_manager()
    assert _all_collections(manager) == [name]
    [entry] = manager.list_indexes()
    assert entry["chunk_count"] == chunk_count and index_info.entry_name(entry) == "Vault_Finto"


def test_rifare_un_indice_non_tocca_gli_altri_e_non_fa_doppioni(tmp_path):
    a = _folder(tmp_path, "Vault_A", notes=3)
    manager_a = _manager(a)
    assert manager_a.index_documents()
    assert _manager(_folder(tmp_path, "Vault_B", notes=2)).index_documents()
    ids_b = sorted(_new_manager().vector_store.collection.get()["ids"])

    (a / "nuova.md").write_text("# Nuova\n\n" + "parola in più " * 80, encoding="utf-8")
    redo = _manager(a, chunk_size=400, chunk_overlap=0)
    assert redo.index_documents()

    manager = _new_manager()
    assert _names(manager) == ["Vault_A", "Vault_B"]
    by_name = {index_info.entry_name(e): e for e in manager.list_indexes()}
    assert by_name["Vault_A"]["document_count"] == 4
    assert index_info.format_params(by_name["Vault_A"]["info"]) == "400/0"
    manager.use_index(by_name["Vault_B"]["name"])
    assert sorted(manager.vector_store.collection.get()["ids"]) == ids_b
    assert len(_all_collections(manager)) == 2


def test_cancellare_un_indice_solo(tmp_path):
    assert _manager(_folder(tmp_path, "Vault_A", notes=3)).index_documents()
    assert _manager(_folder(tmp_path, "Vault_B", notes=2)).index_documents()
    last = _manager(_folder(tmp_path, "Vault_C", notes=2))
    assert last.index_documents()
    by_name = {index_info.entry_name(e): e for e in last.list_indexes()}

    # ne cancello uno che non è in uso: quello in uso resta
    assert last.delete_index(by_name["Vault_A"]["name"])
    assert _names(last) == ["Vault_C", "Vault_B"]
    assert index_info.entry_name(last.active_index()) == "Vault_C"

    # cancello quello in uso: passa al più recente fra quelli rimasti, e se lo ricorda
    assert last.delete_index(by_name["Vault_C"]["name"])
    assert _names(last) == ["Vault_B"]
    assert index_info.entry_name(last.active_index()) == "Vault_B"
    assert _sources_found(last) == {"Vault_B"}
    manager = _new_manager()
    assert index_info.entry_name(manager.active_index()) == "Vault_B"
    assert manager.get_stats()["chunk_count"] == by_name["Vault_B"]["chunk_count"]


# ============================================================================
# 5. I dati per file, in ogni chunk
# ============================================================================

def test_i_dati_per_file_stanno_in_ogni_chunk_con_il_percorso_relativo_giusto(tmp_path):
    from rag.models import file_fingerprint

    folder = _folder(tmp_path, "Vault_Finto", notes=2, size=1200)
    sub = folder / "progetti" / "cliente"
    sub.mkdir(parents=True)
    (sub / "verbale.md").write_text("# Verbale\n\n" + "parola riunione " * 90, encoding="utf-8")
    os.utime(sub / "verbale.md", ns=(1_750_000_000_500_000_000, 1_750_000_000_500_000_000))

    manager = _manager(folder)
    assert manager.index_documents()
    stored = manager.vector_store.collection.get(include=["metadatas"])
    metadatas = stored["metadatas"]
    assert len(metadatas) == manager.get_stats()["chunk_count"] > 6

    files = {p.relative_to(folder).as_posix(): p for p in folder.rglob("*.md")}
    assert {m["rel_path"] for m in metadatas} == set(files) == {
        "nota_0.md", "nota_1.md", "progetti/cliente/verbale.md"}
    for meta in metadatas:
        path = files[meta["rel_path"]]
        # «source» resta assoluto, per non rompere le citazioni
        assert meta["source"] == str(path) and meta["filename"] == path.name
        assert meta["file_size"] == path.stat().st_size
        assert meta["file_mtime_ns"] == path.stat().st_mtime_ns
        assert meta["file_hash"] == file_fingerprint(path) and len(meta["file_hash"]) == 32
    assert {m["file_mtime_ns"] for m in metadatas if m["rel_path"].endswith("verbale.md")} == {1_750_000_000_500_000_000}

    # l'impronta è del contenuto: toccare il file non la cambia, cambiarlo sì
    before = file_fingerprint(sub / "verbale.md")
    os.utime(sub / "verbale.md", None)
    assert file_fingerprint(sub / "verbale.md") == before
    (sub / "verbale.md").write_text("altro contenuto", encoding="utf-8")
    assert file_fingerprint(sub / "verbale.md") != before


def test_spostando_il_vault_il_percorso_relativo_e_l_impronta_non_cambiano(tmp_path):
    folder = _folder(tmp_path, "Vault_Finto", notes=2)
    (folder / "sotto").mkdir()
    (folder / "sotto" / "nota.md").write_text("# Nota\n\n" + "parola " * 100, encoding="utf-8")
    manager = _manager(folder)
    assert manager.index_documents()
    before = {(m["rel_path"], m["file_hash"], m["file_size"])
              for m in manager.vector_store.collection.get(include=["metadatas"])["metadatas"]}

    moved = tmp_path / "altrove" / "Vault_Spostato"
    moved.parent.mkdir()
    folder.rename(moved)
    again = _manager(moved)
    assert again.index_documents()
    after = {(m["rel_path"], m["file_hash"], m["file_size"])
             for m in again.vector_store.collection.get(include=["metadatas"])["metadatas"]}
    assert after == before, "al giro 13 basterà per capire che i file sono gli stessi"


# ============================================================================
# Mai password o token nei metadati
# ============================================================================

def test_nessuna_credenziale_nei_metadati(tmp_path, monkeypatch):
    from rag import KnowledgeBaseManager, MediaWikiAdapter, TextChunker
    from rag.models import Document

    config = {
        "url": "https://botuser:pass-nell-url@wiki.example.com/?token=tok-nell-url",
        "api_path": "/w/api.php",
        "namespaces": [0],
        "requires_auth": True,
        "username": "botuser",
        "password": "segretissima-123",
        "api_key": "chiave-456",
        "token": "token-789",
        "source_id": "wiki_associazione",
        "display_name": "Wiki Associazione",
    }
    adapter = MediaWikiAdapter(config)
    pages = [
        Document(f"mediawiki://https://wiki.example.com/wiki/Pagina_{i}", "testo della pagina " * 40,
                 {"wiki_url": "https://wiki.example.com", "title": f"Pagina {i}"})
        for i in range(3)
    ]
    monkeypatch.setattr(adapter, "load_documents", lambda *a, **k: pages)

    manager = KnowledgeBaseManager()
    manager.set_chunker(TextChunker(chunk_size=200, chunk_overlap=50))
    manager.set_adapter(adapter)
    assert manager.index_documents()

    [entry] = _new_manager().list_indexes()
    info = entry["info"]
    assert info["source"] == "https://wiki.example.com" and info["source_type"] == "mediawiki"
    assert info["name"] == "Wiki Associazione" and info["source_id"] == "wiki_associazione"
    assert info["key"] == "https://wiki.example.com|/w/api.php"
    assert index_info.entry_label(entry).startswith("🌐 Wiki Associazione · 3 doc · ")

    collection = manager.vector_store.collection
    everything = json.dumps(
        [entry, collection.name, collection.metadata, collection.get(include=["metadatas"])["metadatas"]],
        ensure_ascii=False, default=str,
    )
    preference = (Path(manager.vector_store.persist_path).parent / "active_index.json").read_text(encoding="utf-8")
    for secret in ("segretissima-123", "chiave-456", "token-789", "pass-nell-url", "tok-nell-url", "botuser"):
        assert secret not in everything and secret not in preference, secret
    assert not any(k in collection.metadata for k in ("index_username", "index_password", "index_token"))


# ============================================================================
# 9. Due schede del browser
# ============================================================================

def test_due_schede_se_una_rifa_o_cancella_l_altra_rilegge_e_lo_dice(tmp_path):
    from rag import KnowledgeBaseManager

    folder = _folder(tmp_path, "Vault_A", notes=3)
    assert _manager(_folder(tmp_path, "Vault_B", notes=2)).index_documents()
    tab_one = _manager(folder)
    assert tab_one.index_documents()
    tab_two = KnowledgeBaseManager()  # un'altra scheda: la sua raccolta in mano
    assert index_info.entry_name(tab_two.active_index()) == "Vault_A"
    assert tab_two.vector_store.index_changed is None

    # la prima scheda rifà l'indice: la raccolta che la seconda ha in mano non esiste più
    assert tab_one.index_documents()
    stats = tab_two.get_stats()
    assert stats["document_count"] == 3 and stats["chunk_count"] > 0, "niente errore di ChromaDB"
    assert "rifatto da un'altra scheda" in tab_two.vector_store.index_changed
    tab_two.vector_store.index_changed = None
    assert _sources_found(tab_two) == {"Vault_A"}

    # la prima scheda lo cancella: la seconda passa all'indice che resta, e lo dice
    assert tab_one.delete_index(tab_one.get_stats()["index_name"])
    assert _sources_found(tab_two) == {"Vault_B"}
    assert "non c'è più" in tab_two.vector_store.index_changed
    assert "«Vault_B»" in tab_two.vector_store.index_changed
    tab_two.vector_store.index_changed = None

    # cancellato anche l'ultimo: nessun indice, nessun errore
    assert tab_one.delete_index(tab_one.get_stats()["index_name"])
    assert tab_two.search("parola") == []
    assert tab_two.get_stats()["chunk_count"] == 0 and tab_two.is_indexed() is False
    # e un indice nato nell'altra scheda si vede
    assert tab_one.index_documents()
    assert tab_two.is_indexed() and _names(tab_two) == ["Vault_A"]


# ============================================================================
# La KB delle chat non si tocca
# ============================================================================

def test_la_kb_delle_chat_resta_intatta(tmp_path, monkeypatch):
    import chromadb

    from core import kb_chat_indexer
    from core.kb_chat_indexer import index_chat_to_kb
    from tests.test_kb_chat_indexer import _make_chat

    monkeypatch.setattr(kb_chat_indexer, "CHAT_KB_PERSIST_PATH", str(tmp_path / "chat_kb_vs"))
    monkeypatch.setattr(kb_chat_indexer, "CHAT_KB_META_FILE", tmp_path / "chat_kb_meta.json")
    assert index_chat_to_kb(_make_chat(chat_id="chat_vera")) > 0

    def chat_kb():
        client = chromadb.PersistentClient(path=str(tmp_path / "chat_kb_vs"))
        collection = client.get_collection("deepaiug_chat_kb")
        return [c.name for c in client.list_collections()], sorted(collection.get()["ids"]), collection.metadata

    before = chat_kb()
    assert before[0] == ["deepaiug_chat_kb"] and before[1]

    # indicizzo, rifaccio, cancello, riavvio: la KB delle chat è un'altra cartella e un'altra raccolta
    a = _folder(tmp_path, "Vault_A", notes=2)
    manager = _manager(a)
    assert manager.index_documents() and manager.index_documents()
    assert _manager(_folder(tmp_path, "Vault_B", notes=2)).index_documents()
    manager = _new_manager()
    assert "deepaiug_chat_kb" not in _all_collections(manager)
    assert not index_info.is_index_collection("deepaiug_chat_kb")
    for entry in manager.list_indexes():
        assert manager.delete_index(entry["name"])
    _new_manager()
    assert chat_kb() == before


# ============================================================================
# 6. Il pannello nella barra laterale
# ============================================================================

def _expander(at, label):
    return next(e for e in at.sidebar.expander if e.label == label)


def _menu(at):
    return next((s for s in at.sidebar.selectbox if s.label == "Indice in uso"), None)


def _click(at, label):
    next(b for b in at.sidebar.button if b.label == label).click().run()
    assert not at.exception, at.exception


NEW_SOURCE = "➕ Indicizza una sorgente nuova"


def test_nel_pannello_senza_indici_il_riquadro_e_aperto(monkeypatch, tmp_path):
    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    assert _menu(at) is None, "senza indici il menu non c'è"
    assert _expander(at, NEW_SOURCE).proto.expanded is True
    assert "Nessun indice ancora" in _sidebar_text(at)
    assert not any(b.label in ("♻️ Rifai", "🗑️ Cancella") or b.key == "kb_index_update" for b in at.sidebar.button)
    assert any("non indicizzata" in w.value for w in at.warning)
    # dentro il riquadro c'è tutto quello di prima: tipo di sorgente, chunk
    assert any(s.label in ("Seleziona sorgente", "Tipo sorgente") for s in at.sidebar.selectbox)
    assert any(s.label == "Dimensione chunk (caratteri)" for s in at.sidebar.slider)


def test_nel_pannello_il_menu_propone_gli_indici_e_la_ricerca_usa_quello_scelto(monkeypatch, tmp_path):
    assert _manager(_folder(tmp_path, "Vault_A", notes=3)).index_documents()
    indexed_b = _manager(_folder(tmp_path, "Vault_B", notes=5), chunk_size=400, chunk_overlap=0)
    assert indexed_b.index_documents()
    _restart()

    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    menu = _menu(at)
    by_name = {index_info.entry_name(e): e for e in at.session_state["kb_manager"].list_indexes()}
    assert list(menu.options) == [
        index_info.entry_label(by_name["Vault_B"]), index_info.entry_label(by_name["Vault_A"])]
    assert menu.options[1].startswith("📁 Vault_A · 3 doc · ")
    # all'avvio è scelto l'indice attivo; con almeno un indice il riquadro è chiuso
    assert menu.value == by_name["Vault_B"]["name"]
    assert _expander(at, NEW_SOURCE).proto.expanded is False
    banner = next(s.value for s in at.success if "Knowledge Base ATTIVA" in s.value)
    assert "Vault_B · 5 documenti | " in banner and banner.endswith("chunk 400/0")
    assert "Sorgente: **Vault_B**" in _sidebar_text(at)
    assert at.session_state["vault_file_count"] == 5

    # scelgo l'altro dal menu: niente percorso da riscrivere, niente indicizzazione
    from rag import KnowledgeBaseManager

    calls = []
    monkeypatch.setattr(KnowledgeBaseManager, "index_documents", lambda self, *a, **k: calls.append(1) or False)
    menu.set_value(by_name["Vault_A"]["name"]).run()
    assert not at.exception, at.exception
    assert calls == []
    banner = next(s.value for s in at.success if "Knowledge Base ATTIVA" in s.value)
    assert "Vault_A · 3 documenti | " in banner and banner.endswith("chunk 200/50")
    side = _sidebar_text(at)
    assert "Sorgente: **Vault_A**" in side and "chunk 200/50" in side
    assert at.session_state["vault_file_count"] == 3
    # la ricerca usa l'indice scelto, e solo quello
    assert _sources_found(at.session_state["kb_manager"]) == {"Vault_A"}
    # e si salva con la conversazione
    from ui.sidebar import knowledge_base as panel

    from types import SimpleNamespace

    with monkeypatch.context() as patch:
        patch.setattr(panel, "st", SimpleNamespace(session_state={
            "use_knowledge_base": True, "kb_folder_path": "un percorso scritto nel campo",
            "kb_manager": at.session_state["kb_manager"],
        }))
        fields = panel.conversation_kb_fields()
    assert fields == {"kb_folder_path": str(tmp_path / "Vault_A"), "kb_index": by_name["Vault_A"]["name"]}

    # dopo un riavvio è ancora lui
    _restart()
    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    assert _menu(at).value == by_name["Vault_A"]["name"]


def test_nel_pannello_cancellare_un_indice_chiede_conferma_e_cancella_solo_quello(monkeypatch, tmp_path):
    assert _manager(_folder(tmp_path, "Vault_A", notes=3)).index_documents()
    assert _manager(_folder(tmp_path, "Vault_B", notes=2)).index_documents()
    _restart()
    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)

    _click(at, "🗑️ Cancella")
    assert any("Cancellare l'indice di «Vault_B»" in w.value for w in at.sidebar.warning)
    assert len(at.session_state["kb_manager"].list_indexes()) == 2, "senza conferma non si cancella"
    _click(at, "❌ Annulla")
    assert len(at.session_state["kb_manager"].list_indexes()) == 2
    assert not any("Cancellare l'indice" in w.value for w in at.sidebar.warning)

    _click(at, "🗑️ Cancella")
    _click(at, "✅ Cancella")
    manager = at.session_state["kb_manager"]
    assert _names(manager) == ["Vault_A"]
    assert "Indice di «Vault_B» cancellato" in _sidebar_text(at)
    assert _menu(at).value == manager.list_indexes()[0]["name"], "il menu passa all'indice rimasto"
    banner = next(s.value for s in at.success if "Knowledge Base ATTIVA" in s.value)
    assert "Vault_A · 3 documenti" in banner

    # cancellato anche l'ultimo: il riquadro si apre
    _click(at, "🗑️ Cancella")
    _click(at, "✅ Cancella")
    assert _menu(at) is None and _expander(at, NEW_SOURCE).proto.expanded is True


def test_nel_pannello_rifai_usa_i_dati_registrati_e_chiede_conferma(monkeypatch, tmp_path):
    folder = _folder(tmp_path, "Vault_A", notes=3)
    (folder / ".obsidian").mkdir()
    (folder / "templates").mkdir()
    (folder / "templates" / "modello.md").write_text("# Modello\n\n" + "parola " * 100, encoding="utf-8")
    first = _manager(folder)
    assert first.index_documents()
    assert first.get_stats()["document_count"] == 3, "templates/ è escluso"
    assert _manager(_folder(tmp_path, "Vault_B", notes=2)).index_documents()
    ids_b = sorted(_new_manager().vector_store.collection.get()["ids"])
    (folder / "nuova.md").write_text("# Nuova\n\n" + "parola " * 100, encoding="utf-8")
    (folder / "appunti.txt").write_text("un file che l'indice non leggeva", encoding="utf-8")
    _restart()

    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    manager = at.session_state["kb_manager"]
    by_name = {index_info.entry_name(e): e for e in manager.list_indexes()}
    _menu(at).set_value(by_name["Vault_A"]["name"]).run()

    _click(at, "♻️ Rifai")  # v1.18.0: «🔄» ora è di «Aggiorna»
    warning = next(w.value for w in at.sidebar.warning if "Rifaccio l'indice" in w.value)
    assert "«Vault_A» con chunk 1200/200 (ora è 200/50)" in warning
    assert "circa " in warning and "resta in uso finché il nuovo non è completo" in warning
    assert manager.active_index()["info"]["chunk_size"] == 200, "senza conferma non si rifà"

    _click(at, "✅ Rifai")
    entry = at.session_state["kb_manager"].active_index()
    assert index_info.entry_name(entry) == "Vault_A"
    # percorso, estensioni ed esclusioni registrati: la nota nuova sì, il .txt e templates/ no
    assert entry["document_count"] == 4
    assert index_info.format_params(entry["info"]) == "1200/200"
    assert "Indicizzazione completata: 4 documenti | " in _sidebar_text(at)
    assert _menu(at).value == entry["name"]
    # l'altro indice non è stato toccato
    manager = at.session_state["kb_manager"]
    manager.use_index(by_name["Vault_B"]["name"])
    assert sorted(manager.vector_store.collection.get()["ids"]) == ids_b


def test_nel_pannello_rifai_quando_non_si_puo_lo_dice(monkeypatch, tmp_path):
    import shutil

    from ui.sidebar import knowledge_base as panel

    folder = _folder(tmp_path, "Vault_A", notes=2)
    manager = _manager(folder)
    assert manager.index_documents()
    [entry] = manager.list_indexes()
    source_type, config, problem = panel._rebuild_config(entry)
    assert (source_type, problem) == ("local", None)
    assert config == {"folder_path": str(folder.resolve()), "extensions": [".md"],
                      "recursive": True, "exclude_patterns": []}

    # la cartella non c'è più
    shutil.rmtree(folder)
    assert panel._rebuild_config(entry)[:2] == (None, None)
    assert "non c'è più" in panel._rebuild_config(entry)[2]

    # una wiki configurata a mano: le credenziali non le abbiamo, ed è giusto
    wiki = {"name": "kb_mediawiki_x", "info": {
        "source": "https://wiki.example.com", "source_type": "mediawiki", "kind": "mediawiki"}}
    assert "configurata a mano" in panel._rebuild_config(wiki)[2]
    assert NEW_SOURCE in panel._rebuild_config(wiki)[2]

    # una wiki di wiki_sources.yaml: la configurazione del file
    yaml_config = {"sources": {"wiki_test": {
        "type": "mediawiki", "name": "Wiki di prova", "url": "https://wiki.example.com", "password": "dal-file"}}}
    monkeypatch.setattr(panel, "load_wiki_config", lambda: yaml_config)
    monkeypatch.setattr(panel, "is_source_type_available", lambda t: True)
    wiki["info"]["source_id"] = "wiki_test"
    source_type, config, problem = panel._rebuild_config(wiki)
    assert (source_type, problem) == ("mediawiki", None)
    assert config["url"] == "https://wiki.example.com" and config["password"] == "dal-file"
    assert config["source_id"] == "wiki_test" and config["display_name"] == "Wiki di prova"
    wiki["info"]["source_id"] = "tolta_dal_file"
    assert "configurata a mano" in panel._rebuild_config(wiki)[2]

    # l'indice di prima senza sorgente registrata
    old = {"name": "wiki_knowledge_base", "info": {"documents": 4}}
    assert "non è registrata la sorgente" in panel._rebuild_config(old)[2]


def test_nel_pannello_indicizzare_una_sorgente_nuova_lascia_gli_altri_indici(monkeypatch, tmp_path):
    assert _manager(_folder(tmp_path, "Vault_A", notes=3)).index_documents()
    new = _folder(tmp_path, "Vault_Nuovo", notes=2)
    (new / ".obsidian").mkdir()
    _restart()

    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    source = next(s for s in at.sidebar.selectbox if s.label in ("Seleziona sorgente", "Tipo sorgente"))
    source.set_value(next(o for o in source.options if "Obsidian" in o)).run()
    path = next(t for t in at.sidebar.text_input if t.label.startswith("Percorso"))
    path.set_value(str(new)).run()
    assert "non ha ancora un indice: gli altri indici restano" in _sidebar_text(at)
    _click(at, "🔄 Indicizza Vault Obsidian")

    manager = at.session_state["kb_manager"]
    assert _names(manager) == ["Vault_Nuovo", "Vault_A"]
    # l'indice appena fatto è quello in uso, e il menu lo segue
    assert index_info.entry_name(manager.active_index()) == "Vault_Nuovo"
    assert _menu(at).value == manager.active_index()["name"]
    assert _menu(at).options[0].startswith("🟣 Vault_Nuovo · 2 doc · ")
    assert "Indicizzazione completata: 2 documenti | " in _sidebar_text(at)
    assert at.session_state["active_vault"]["type"] == "obsidian"


def test_nel_pannello_un_indice_da_rifare_lo_dice(monkeypatch, tmp_path):
    assert _manager(_folder(tmp_path, "Vault_A", notes=3)).index_documents()
    monkeypatch.setattr(embeddings, "EMBEDDING_MODEL_TAG", "modello/nuovo-finto")
    _restart()

    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    assert _menu(at).options[0].endswith("· da rifare")
    assert any("è da rifare" in w.value for w in at.sidebar.warning)
    assert any("l'indice in uso è da rifare" in w.value for w in at.warning)
    assert not any("Knowledge Base ATTIVA" in s.value for s in at.success)
    assert len(at.session_state["kb_manager"].list_indexes()) == 1, "non si azzera in silenzio"


def test_nel_pannello_se_un_altra_scheda_cancella_l_indice_lo_dice(monkeypatch, tmp_path):
    assert _manager(_folder(tmp_path, "Vault_A", notes=3)).index_documents()
    assert _manager(_folder(tmp_path, "Vault_B", notes=2)).index_documents()
    _restart()
    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    in_use = at.session_state["kb_manager"].active_index()["name"]

    from rag import KnowledgeBaseManager

    other_tab = KnowledgeBaseManager()
    assert other_tab.delete_index(in_use)
    at.run()
    assert not at.exception, at.exception
    assert any("non c'è più" in i.value and "«Vault_A»" in i.value for i in at.sidebar.info)
    assert _menu(at).options[0].startswith("📁 Vault_A")
    banner = next(s.value for s in at.success if "Knowledge Base ATTIVA" in s.value)
    assert "Vault_A · 3 documenti" in banner


# ============================================================================
# 8. Le conversazioni salvate
# ============================================================================

def test_una_conversazione_salvata_attiva_il_suo_indice(monkeypatch, tmp_path):
    folder_a = _folder(tmp_path, "Vault_A", notes=3)
    (folder_a / ".obsidian").mkdir()
    assert _manager(folder_a).index_documents()
    assert _manager(_folder(tmp_path, "Vault_B", notes=2)).index_documents()
    _restart()

    from rag import KnowledgeBaseManager

    calls = []
    monkeypatch.setattr(KnowledgeBaseManager, "index_documents", lambda self, *a, **k: calls.append(1) or False)
    conv_dir = tmp_path / "conversations"
    conv_dir.mkdir()
    chat_id = _saved_conversation(conv_dir, folder_a)
    at, _ = _app(monkeypatch, tmp_path)
    assert index_info.entry_name(at.session_state["kb_manager"].active_index()) == "Vault_B"
    _open_conversation(at, chat_id)

    assert calls == [], "mai un'indicizzazione partita da sola"
    manager = at.session_state["kb_manager"]
    assert index_info.entry_name(manager.active_index()) == "Vault_A"
    assert "kb_conversation_notice" not in at.session_state
    assert _menu(at).value == manager.active_index()["name"]
    banner = next(s.value for s in at.success if "Knowledge Base ATTIVA" in s.value)
    assert "Vault_A · 3 documenti" in banner
    assert at.session_state["active_vault"]["type"] == "obsidian"
    assert _expander(at, NEW_SOURCE).proto.expanded is False
    # il campo del percorso del vault ora si riempie (fino alla 1.16.3 restava vuoto)
    source = next(s for s in at.sidebar.selectbox if s.label in ("Seleziona sorgente", "Tipo sorgente"))
    assert "Obsidian" in source.value
    path = next(t for t in at.sidebar.text_input if t.label.startswith("Percorso"))
    assert path.value == str(folder_a)


def test_una_conversazione_salvata_senza_indice_avvisa_e_propone_la_sua_cartella(monkeypatch, tmp_path):
    assert _manager(_folder(tmp_path, "Vault_B", notes=2)).index_documents()
    lonely = _folder(tmp_path, "Senza_Indice", notes=2)
    (lonely / ".obsidian").mkdir()
    _restart()

    from rag import KnowledgeBaseManager

    calls = []
    monkeypatch.setattr(KnowledgeBaseManager, "index_documents", lambda self, *a, **k: calls.append(1) or False)
    conv_dir = tmp_path / "conversations"
    conv_dir.mkdir()
    chat_id = _saved_conversation(conv_dir, lonely)
    at, _ = _app(monkeypatch, tmp_path)
    _open_conversation(at, chat_id)

    assert calls == []
    notice = at.session_state["kb_conversation_notice"]
    assert "«Senza_Indice», che non ha un indice" in notice and "L'indice in uso è «Vault_B»" in notice
    assert any(notice == w.value for w in at.sidebar.warning)
    assert index_info.entry_name(at.session_state["kb_manager"].active_index()) == "Vault_B"
    # il riquadro si apre, con il tipo giusto e il percorso già scritto
    assert _expander(at, NEW_SOURCE).proto.expanded is True
    path = next(t for t in at.sidebar.text_input if t.label.startswith("Percorso"))
    assert path.value == str(lonely)
    # scegliendo un indice dal menu l'avviso se ne va
    assert "kb_conversation_notice" in at.session_state


def test_una_conversazione_salvata_con_la_raccolta_attiva_anche_l_indice_di_una_wiki(monkeypatch, tmp_path):
    # dalla 1.17.0 con la conversazione si salva la raccolta in uso: vale per tutti i tipi
    from tests.test_kb_chat_indexer import _make_chat

    folder = _folder(tmp_path, "Vault_A", notes=2)
    first = _manager(folder)
    assert first.index_documents()
    saved_name = first.get_stats()["index_name"]
    assert _manager(_folder(tmp_path, "Vault_B", notes=2)).index_documents()
    _restart()

    conv_dir = tmp_path / "conversations"
    conv_dir.mkdir()
    chat = _make_chat("20261206_100005", includi_in_kb=False)
    chat["knowledge_base"] = {"use_knowledge_base": True, "kb_folder_path": "", "kb_index": saved_name}
    (conv_dir / "conv_20261206_100005.json").write_text(json.dumps(chat, ensure_ascii=False), encoding="utf-8")
    at, _ = _app(monkeypatch, tmp_path)
    _open_conversation(at, "20261206_100005")
    assert at.session_state["kb_manager"].active_index()["name"] == saved_name
    assert "kb_conversation_notice" not in at.session_state

    from core.persistence import extract_kb_settings

    assert extract_kb_settings(chat)["kb_index"] == saved_name
    assert extract_kb_settings({})["kb_index"] == ""
