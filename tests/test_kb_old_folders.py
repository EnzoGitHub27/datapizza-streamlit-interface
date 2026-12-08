# tests/test_kb_old_folders.py
# DeepAiUG v1.18.1 — giro 15: l'indice tolto lascia libero il disco.
# ============================================================================
# ChromaDB 1.4.1, quando una raccolta viene tolta, la cancella dal database ma
# lascia sul disco la cartella del suo indice (un nome a UUID dentro la
# cartella del vectorstore). Qui: la cartella dell'indice tolto sparisce
# («Rifai», «Cancella», «Butta via», le provvisorie tolte all'avvio), e mai
# prima che l'indice nuovo sia al suo posto; le cartelle rimaste dalle versioni
# di prima si tolgono solo con «Libera spazio»; non si tocca niente che non
# sia una cartella a UUID non più usata; una cancellazione che fallisce non
# rompe niente; e i file dell'indice tolto, che ChromaDB tiene aperti fino al
# riavvio (un limite che resta), non crescono più di quanto si sa.
# Modello FINTO, ChromaDB vero in cartelle temporanee, niente rete.
# ============================================================================

import os
import shutil
import uuid
from pathlib import Path

import pytest

from rag import index_info, vector_store
from tests.test_kb_index_visible import (  # noqa: F401  (fake_model è un fixture)
    _app, _folder, _manager, _restart, _sidebar_text, fake_model,
)
from tests.test_kb_incremental import _interrupted_first_indexing, _stop_after


def _vs(manager) -> Path:
    return Path(manager.vector_store.persist_path)


def _folders(manager):
    return sorted(d.name for d in _vs(manager).iterdir() if d.is_dir())


def _index_folder(manager, name):
    """La cartella dell'indice `name`: il segmento della raccolta che ha una cartella."""
    [found] = [s for s in manager.vector_store._segment_ids(name) if (_vs(manager) / s).is_dir()]
    return found


def _old_folder(manager, size=2048):
    """Una cartella come quelle lasciate dalle versioni di prima: un UUID che nessuno usa."""
    folder = _vs(manager) / str(uuid.uuid4())
    folder.mkdir()
    (folder / "data_level0.bin").write_bytes(b"x" * size)
    (folder / "header.bin").write_bytes(b"x" * 100)
    return folder


def _two_indexes(tmp_path):
    """Due indici: quello di Vault_A (in uso alla fine) e quello di Vault_B, il vicino."""
    from rag import LocalFolderAdapter

    folder_a = _folder(tmp_path, "Vault_A", notes=4)
    folder_b = _folder(tmp_path, "Vault_B", notes=4)
    manager = _manager(folder_b)
    assert manager.index_documents()
    name_b = manager.active_index()["name"]
    manager.set_adapter(LocalFolderAdapter(
        {"folder_path": str(folder_a), "extensions": [".md"], "recursive": True}
    ))
    assert manager.index_documents()
    return manager, manager.active_index()["name"], name_b


def _search_in(manager, name, back_to):
    assert manager.use_index(name)
    found = manager.search("parola nota", 3)
    assert manager.use_index(back_to)
    return found


def _distances(found):
    """Dopo un riavvio ChromaDB ricarica l'indice e, fra chunk alla stessa distanza (il
    modello finto ne dà molti), può sceglierne altri: si confrontano le distanze."""
    return [r["distance"] for r in found]


# ============================================================================
# B. La cartella dell'indice tolto si cancella
# ============================================================================

def test_dopo_rifai_ripetuti_le_cartelle_sono_quelle_degli_indici_vivi(tmp_path):
    manager, name_a, name_b = _two_indexes(tmp_path)
    before = _search_in(manager, name_b, name_a)
    folder_b = _index_folder(manager, name_b)
    assert len(_folders(manager)) == 2

    for _ in range(5):
        old = _index_folder(manager, name_a)
        assert manager.index_documents()
        assert old not in _folders(manager), "la cartella dell'indice vecchio è sparita"
        assert sorted([_index_folder(manager, name_a), folder_b]) == _folders(manager)
        # l'indice vicino resta intatto, durante e dopo
        assert _search_in(manager, name_b, name_a) == before

    assert manager.orphan_folders() == {"count": 0, "bytes": 0, "names": []}
    assert len(manager.list_indexes()) == 2 and manager.search("parola")


def test_la_cartella_vecchia_resta_finche_l_indice_nuovo_non_e_al_suo_posto(tmp_path, monkeypatch):
    folder = _folder(tmp_path, notes=4)
    manager = _manager(folder)
    assert manager.index_documents()
    name = manager.active_index()["name"]
    old = _index_folder(manager, name)
    chunks = manager.get_stats()["chunk_count"]
    seen = {}
    store = manager.vector_store
    real_remove = store._remove_folders

    def spy(names):
        # quando si toglie la cartella vecchia, l'indice nuovo ha già il suo nome
        seen["names"] = list(names)
        seen["new_in_place"] = name in store._names() and old not in store._segment_ids(name)
        return real_remove(names)

    # un «Rifai» interrotto: l'indice di prima e la sua cartella restano
    real_begin = store.begin_index

    def begin_and_stop(index_name):
        provisional = real_begin(index_name)
        _stop_after(monkeypatch, provisional, 0, RuntimeError("disco pieno (finto)"))
        return provisional

    with monkeypatch.context() as patch:
        patch.setattr(store, "begin_index", begin_and_stop)
        assert manager.index_documents() is False
    assert (_vs(manager) / old).is_dir() and _index_folder(manager, name) == old
    assert manager.get_stats()["chunk_count"] == chunks and manager.search("parola")

    monkeypatch.setattr(store, "_remove_folders", spy)
    assert manager.index_documents()
    assert old in seen["names"] and seen["new_in_place"] is True
    assert not (_vs(manager) / old).exists()


def test_cancella_e_butta_via_tolgono_la_cartella_e_solo_quella(tmp_path, monkeypatch):
    manager, name_a, name_b = _two_indexes(tmp_path)
    folder_a, folder_b = _index_folder(manager, name_a), _index_folder(manager, name_b)
    assert manager.delete_index(name_a)
    assert _folders(manager) == [folder_b]

    # «Butta via»: la cartella della provvisoria sparisce, quella dell'indice vicino resta
    _interrupted_first_indexing(tmp_path, monkeypatch, name="Vault_Interrotto")
    [item] = manager.list_interrupted()
    provisional = _index_folder(manager, item["name"])
    assert sorted([folder_b, provisional]) == _folders(manager)
    assert manager.discard_interrupted(item["name"])
    assert _folders(manager) == [folder_b]
    assert manager.use_index(name_b) and manager.search("parola")


def test_la_provvisoria_tolta_all_avvio_non_lascia_la_cartella(tmp_path):
    folder = _folder(tmp_path, notes=3)
    manager = _manager(folder)
    assert manager.index_documents()
    name = manager.active_index()["name"]
    kept = _index_folder(manager, name)
    # una provvisoria senza «building», come la lascia una wiki interrotta
    leftover = manager.vector_store.begin_index(name)
    leftover.add(ids=["a", "b"], embeddings=[[1.0, 2.0, 3.0, 4.0]] * 2, documents=["x", "y"])
    assert len(_folders(manager)) == 2

    _restart()
    restarted = _manager(folder)
    assert _folders(restarted) == [kept]
    assert restarted.search("parola")


# ============================================================================
# Che cosa non si tocca mai, e la cancellazione che fallisce
# ============================================================================

def test_non_si_tocca_cio_che_non_e_una_cartella_a_uuid_non_usata(tmp_path):
    manager, name_a, name_b = _two_indexes(tmp_path)
    vs = _vs(manager)
    live = {_index_folder(manager, name_a), _index_folder(manager, name_b)}
    orphan = _old_folder(manager)

    (vs / "appunti").mkdir()
    (vs / "appunti" / "nota.txt").write_text("mia", encoding="utf-8")
    not_uuid = vs / (str(uuid.uuid4()) + "-copia")
    not_uuid.mkdir()
    upper = vs / str(uuid.uuid4()).upper()  # non è il nome che scrive ChromaDB
    upper.mkdir()
    a_file = vs / str(uuid.uuid4())
    a_file.write_text("un file, non una cartella", encoding="utf-8")
    nested = vs / "appunti" / str(uuid.uuid4())  # non è figlia diretta
    nested.mkdir()
    outside = tmp_path / "fuori"
    outside.mkdir()
    (outside / "prezioso.txt").write_text("non toccare", encoding="utf-8")
    link = vs / str(uuid.uuid4())
    try:
        link.symlink_to(outside, target_is_directory=True)
    except OSError:
        link = None  # dove i collegamenti non si possono creare

    found = manager.orphan_folders()
    assert found["names"] == [orphan.name] and found["count"] == 1 and found["bytes"] == 2148

    # anche chiedendolo per nome, la regola vale
    store = manager.vector_store
    asked = [*live, "appunti", not_uuid.name, upper.name, a_file.name, "../fuori", str(outside)]
    if link is not None:
        asked.append(link.name)
    assert store._remove_folders(asked) == []

    result = manager.remove_orphan_folders()
    assert (result["count"], result["bytes"], result["failed"], result["blocked"]) == (1, 2148, 0, None)
    assert not orphan.exists()
    for kept in ("appunti", not_uuid.name, upper.name, a_file.name, *live):
        assert (vs / kept).exists(), kept
    assert nested.is_dir() and (outside / "prezioso.txt").read_text(encoding="utf-8") == "non toccare"
    if link is not None:
        assert link.is_symlink()
    assert len(manager.list_indexes()) == 2 and manager.search("parola")


def test_se_il_database_non_si_legge_non_si_cancella_niente(tmp_path, monkeypatch):
    folder = _folder(tmp_path, notes=3)
    manager = _manager(folder)
    assert manager.index_documents()
    orphan = _old_folder(manager)
    store = manager.vector_store
    monkeypatch.setattr(store, "_db_query", lambda *a, **k: None)
    assert manager.orphan_folders()["count"] == 0
    assert manager.remove_orphan_folders()["count"] == 0
    assert store._remove_folders([orphan.name]) == []
    assert orphan.is_dir()


def test_se_la_cancellazione_fallisce_l_app_va_avanti_e_la_cartella_resta_per_dopo(tmp_path, monkeypatch, capsys):
    folder = _folder(tmp_path, notes=3)
    manager = _manager(folder)
    assert manager.index_documents()
    name = manager.active_index()["name"]
    old = _index_folder(manager, name)

    def locked(path, *args, **kwargs):
        raise PermissionError(13, "il file è usato da un altro processo (finto)")

    with monkeypatch.context() as patch:
        patch.setattr(shutil, "rmtree", locked)
        assert manager.index_documents(), "«Rifai» riesce lo stesso"
        assert "non cancellata" in capsys.readouterr().out
        assert (_vs(manager) / old).is_dir()
        assert manager.search("parola")
        # la cartella rimasta è fra quelle da liberare; se fallisce ancora, lo dice
        assert manager.orphan_folders()["names"] == [old]
        result = manager.remove_orphan_folders()
        assert (result["count"], result["failed"]) == (0, 1)
        assert "non si è lasciata cancellare" in index_info.cleaned_text(result)

    result = manager.remove_orphan_folders()
    assert (result["count"], result["failed"]) == (1, 0)
    assert _folders(manager) == [_index_folder(manager, name)] and manager.search("parola")


# ============================================================================
# C. «Libera spazio»: le cartelle rimaste dalle versioni di prima
# ============================================================================

def test_la_provvisoria_da_riprendere_non_e_orfana_e_ferma_la_pulizia(tmp_path, monkeypatch):
    folder, name = _interrupted_first_indexing(tmp_path, monkeypatch)
    manager = _manager(folder)
    [item] = manager.list_interrupted()
    provisional = _index_folder(manager, item["name"])
    orphan = _old_folder(manager)

    # la cartella della provvisoria non è fra le orfane
    assert manager.orphan_folders()["names"] == [orphan.name]
    # e finché c'è lei non si pulisce
    assert "a metà" in manager.cleanup_blocked()
    result = manager.remove_orphan_folders()
    assert result["count"] == 0 and result["blocked"]
    assert "Spazio non liberato" in index_info.cleaned_text(result)
    assert orphan.is_dir() and (_vs(manager) / provisional).is_dir()

    # ripresa e finita: l'indice è intero, e adesso si pulisce
    assert manager.resume_index(item["name"])["status"] == "done"
    assert manager.cleanup_blocked() is None
    assert manager.remove_orphan_folders()["count"] == 1
    assert _folders(manager) == [_index_folder(manager, name)]
    assert manager.get_stats()["document_count"] == 8 and manager.search("parola")


def test_non_si_pulisce_mentre_un_altra_scheda_indicizza(tmp_path):
    folder = _folder(tmp_path, notes=3)
    manager = _manager(folder)
    assert manager.index_documents()
    orphan = _old_folder(manager)
    other_tab = _manager(folder)

    with other_tab.vector_store.working("un_altro_indice__tmp"):
        assert "in corso" in manager.cleanup_blocked()
        assert manager.remove_orphan_folders()["count"] == 0
        assert orphan.is_dir()
    assert manager.cleanup_blocked() is None
    assert manager.remove_orphan_folders()["count"] == 1 and not orphan.exists()


def test_le_cartelle_lasciate_dalle_versioni_di_prima_si_tolgono_e_l_indice_resta(tmp_path, monkeypatch):
    manager, name_a, name_b = _two_indexes(tmp_path)
    before = _search_in(manager, name_b, name_a)
    counts = [(e["name"], e["document_count"], e["chunk_count"]) for e in manager.list_indexes()]

    # come fino alla 1.18.0: tre «Rifai» che lasciano la cartella vecchia
    with monkeypatch.context() as patch:
        patch.setattr(manager.vector_store, "_remove_folders", lambda names: [])
        for _ in range(3):
            assert manager.index_documents()
    assert len(_folders(manager)) == 5
    found = manager.orphan_folders()
    assert found["count"] == 3 and found["bytes"] > 0

    result = manager.remove_orphan_folders()
    assert result["count"] == 3 and result["bytes"] == found["bytes"]
    assert len(_folders(manager)) == 2 and manager.orphan_folders()["count"] == 0
    assert [(e["name"], e["document_count"], e["chunk_count"]) for e in manager.list_indexes()] == counts
    assert _search_in(manager, name_b, name_a) == before and manager.search("parola")
    # e dopo un riavvio è tutto come prima
    _restart()
    again = _manager(tmp_path / "Vault_A")
    assert [(e["name"], e["document_count"], e["chunk_count"]) for e in again.list_indexes()] == counts
    assert _distances(_search_in(again, name_b, name_a)) == _distances(before)


def test_i_testi_della_riga_e_del_riepilogo():
    assert index_info.format_mb(176 * 1024 * 1024) == "176 MB"
    assert index_info.format_mb(int(4.3 * 1024 * 1024)) == "4,3 MB"
    assert index_info.format_mb(2148) == "meno di 0,1 MB"
    assert index_info.orphans_text(40, 176 * 1024 * 1024) == "40 cartelle di indici vecchi, 176 MB"
    assert index_info.orphans_text(1, 5 * 1024 * 1024) == "1 cartella di un indice vecchio, 5,0 MB"
    assert index_info.cleaned_text({"count": 40, "bytes": 176 * 1024 * 1024, "failed": 0, "blocked": None}) == (
        "🧹 Spazio liberato: tolte 40 cartelle di indici vecchi, 176 MB."
    )
    assert index_info.cleaned_text({"count": 1, "bytes": 5 * 1024 * 1024, "failed": 2, "blocked": None}) == (
        "🧹 Spazio liberato: tolta 1 cartella di un indice vecchio, 5,0 MB. "
        "2 cartelle non si sono lasciate cancellare: riprova dopo aver riavviato l'app."
    )
    assert index_info.cleaned_text({"count": 0, "bytes": 0, "failed": 0, "blocked": None}) == (
        "ℹ️ Nessuna cartella tolta."
    )


# ============================================================================
# Nell'app: la riga, il pulsante, la conferma, il riepilogo
# ============================================================================

def _button(at, label):
    return next((b for b in at.sidebar.button if b.label == label), None)


def test_nell_app_la_riga_compare_solo_se_serve_e_pulisce_solo_dopo_la_conferma(monkeypatch, tmp_path):
    folder = _folder(tmp_path, "Vault_Finto", notes=3)
    indexed = _manager(folder)
    assert indexed.index_documents()
    kept = _folders(indexed)
    _restart()

    # niente da pulire: la riga non c'è
    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    assert "indici vecchi" not in _sidebar_text(at) and "indice vecchio" not in _sidebar_text(at)
    assert _button(at, "🧹 Libera spazio") is None

    old = [_old_folder(indexed, size=3 * 1024 * 1024) for _ in range(2)]
    at.run()
    assert not at.exception, at.exception
    assert "2 cartelle di indici vecchi, 6,0 MB" in _sidebar_text(at)

    # il pulsante da solo non cancella: chiede
    _button(at, "🧹 Libera spazio").click().run()
    assert not at.exception, at.exception
    assert all(f.is_dir() for f in old)
    assert "Cancellare dal disco 2 cartelle di indici vecchi, 6,0 MB?" in _sidebar_text(at)
    # «Annulla» lascia tutto
    _button(at, "❌ Annulla").click().run()
    # (AppTest somma il giro interrotto da st.rerun e quello nuovo, e in un contenitore
    # tiene quello che il giro interrotto aveva disegnato in più; il browser lo toglie.
    # Un giro pulito dà la pagina com'è.)
    at.run()
    assert all(f.is_dir() for f in old) and _button(at, "✅ Libera spazio") is None

    _button(at, "🧹 Libera spazio").click().run()
    _button(at, "✅ Libera spazio").click().run()
    assert not at.exception, at.exception
    assert not any(f.exists() for f in old)
    side = _sidebar_text(at)
    assert "🧹 Spazio liberato: tolte 2 cartelle di indici vecchi, 6,0 MB." in side
    assert _folders(indexed) == kept and "Sorgente: **Vault_Finto**" in side
    at.run()  # un giro pulito, come sopra
    assert _button(at, "🧹 Libera spazio") is None, "non c'è più niente da pulire"


# ============================================================================
# A. I file aperti: il limite che resta, misurato
# ============================================================================

def _open_files():
    out = []
    for fd in os.listdir("/proc/self/fd"):
        try:
            out.append(os.readlink("/proc/self/fd/" + fd))
        except OSError:
            pass
    return out


@pytest.mark.skipif(not os.path.isdir("/proc/self/fd"), reason="/proc non c'è: i file aperti non si contano")
def test_i_file_dell_indice_tolto_restano_aperti_solo_fino_al_riavvio(tmp_path):
    """
    ChromaDB 1.4.1 non ha un modo per chiudere l'indice di una sola raccolta:
    i 4 file dell'indice tolto restano aperti (cancellati dal disco) finché il
    suo «sistema» non si ferma, cioè fino al riavvio dell'app. Qui si tiene
    fermo quello che si sa: non più di 4 file per «Rifai», nessuno di una
    cartella che c'è ancora, e dopo un riavvio tornano quelli dell'inizio.
    Se un giorno ChromaDB li chiude da sé, questo test continua a passare.
    """
    from chromadb.api.shared_system_client import SharedSystemClient

    manager, name_a, name_b = _two_indexes(tmp_path)
    before = _search_in(manager, name_b, name_a)
    start = len(_open_files())
    rounds = 20
    for _ in range(rounds):
        assert manager.index_documents()
    after = _open_files()
    assert len(after) <= start + 4 * rounds + 8, f"{start} → {len(after)}: più di 4 file per «Rifai»"
    live = set(_folders(manager))
    assert len(live) == 2
    for target in after:
        if ".bin" in target and "(deleted)" not in target:
            assert Path(target).parent.name in live, f"aperto un file di una cartella non viva: {target}"
    assert _search_in(manager, name_b, name_a) == before

    # il riavvio: il sistema di ChromaDB si ferma e i file si chiudono
    SharedSystemClient._identifier_to_system.pop(manager.vector_store.persist_path).stop()
    assert not [t for t in _open_files() if "(deleted)" in t and ".bin" in t]
    _restart()
    again = _manager(tmp_path / "Vault_A")
    assert _distances(_search_in(again, name_b, name_a)) == _distances(before)
    assert len(_open_files()) <= start + 8
