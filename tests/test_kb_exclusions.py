# tests/test_kb_exclusions.py
# DeepAiUG v1.19.0 — giro 16: le cartelle escluse, dal pannello.
# ============================================================================
# Fino alla 1.18.1 le cartelle nascoste (.claude/, .strumenti/) finivano
# nell'indice, le esclusioni non si potevano scrivere da nessuna parte, e una
# esclusione diversa da quella registrata voleva dire rifare tutto l'indice.
# Qui:
#   A1  i nascosti non entrano (cartella, file, sorgente dentro una nascosta);
#   A2  il campo «Cartelle escluse»: che cosa accetta e che cosa rifiuta, il
#       salvataggio con il conto dei file che usciranno ed entreranno;
#   A3  cambiare le esclusioni passa da «Aggiorna» senza ricalcolo, l'indice
#       fatto prima con dentro i nascosti, la cartella con un indice già fatto
#       che si riapre con le sue esclusioni.
# Modello FINTO che ricorda i testi di cui calcola l'embedding, ChromaDB vero
# in cartelle temporanee (tests/conftest.py), documenti inventati, niente rete.
# ============================================================================

from pathlib import Path

import pytest

from rag import index_info
from rag.vault import (
    default_exclusions, exclusion_patterns, exclusions_text, is_hidden, list_files, parse_exclusions,
)
from tests.test_kb_index_visible import _app, _restart, _sidebar_text  # noqa: F401
from tests.test_kb_incremental import (  # noqa: F401  (fake_model è un fixture)
    SpyHelper, _encoded, _interrupted_first_indexing, _note, _stored, fake_model,
)
from tests.test_kb_more_indexes import _new_manager

VISIBLE = ["_demo/mail.md", "_demo/verifica.md", "nota_0.md", "nota_1.md", "progetti/piano.md"]
HIDDEN = [".claude/memoria.md", ".nascosto.md", ".strumenti/script.md", "progetti/.bozze/idea.md"]


def _vault(tmp_path, name="Vault_Prova"):
    """Il vault di prova del giro: .claude/, .strumenti/, _demo/ e un file .nascosto.md."""
    folder = tmp_path / name
    for i, rel in enumerate(VISIBLE + HIDDEN):
        _note(folder, rel, word=f"voce{i}x")
    return folder


def _manager(folder, exclude=None, extensions=(".md",)):
    from rag import KnowledgeBaseManager, LocalFolderAdapter, TextChunker

    manager = KnowledgeBaseManager()
    manager.set_chunker(TextChunker(chunk_size=200, chunk_overlap=50))
    config = {"folder_path": str(folder), "extensions": list(extensions), "recursive": True}
    if exclude is not None:
        config["exclude_patterns"] = list(exclude)
    manager.set_adapter(LocalFolderAdapter(config))
    return manager


def _index(folder, **kwargs):
    manager = _manager(folder, **kwargs)
    assert manager.index_documents()
    return manager, manager.get_stats()["index_name"]


def _files(collection):
    return sorted({meta["rel_path"] for meta in collection.get(include=["metadatas"])["metadatas"]})


def _rows(collection):
    """{id: (rel_path, numero, testo, vettore)}: per vedere che un chunk è proprio quello di prima."""
    got = collection.get(include=["documents", "metadatas", "embeddings"])
    return {
        chunk_id: (meta["rel_path"], meta["chunk_index"], text, tuple(float(x) for x in vector))
        for chunk_id, text, meta, vector in zip(got["ids"], got["documents"], got["metadatas"], got["embeddings"])
    }


def _old_index_with_hidden(folder, monkeypatch, **kwargs):
    """Un indice come lo faceva la 1.18.1: con dentro i file nascosti."""
    with monkeypatch.context() as patch:
        patch.setattr("rag.vault.is_hidden", lambda file_path, root: False)
        return _index(folder, **kwargs)


# ============================================================================
# A1. I nascosti non entrano
# ============================================================================

def test_le_cartelle_e_i_file_nascosti_non_entrano(tmp_path):
    folder = _vault(tmp_path)
    found = [p.relative_to(folder).as_posix() for p in list_files(str(folder), [".md"], True, [])]
    assert found == VISIBLE
    # anche senza sottocartelle, e anche se la cartella nascosta è più giù
    assert [p.name for p in list_files(str(folder), [".md"], False, [])] == ["nota_0.md", "nota_1.md"]
    assert is_hidden(folder / "progetti" / ".bozze" / "idea.md", folder)
    assert is_hidden(folder / ".nascosto.md", folder)
    assert not is_hidden(folder / "progetti" / "piano.md", folder)

    manager, _ = _index(folder, exclude=[])
    assert _files(manager.vector_store.collection) == VISIBLE
    assert manager.get_stats()["document_count"] == len(VISIBLE)
    # non è una voce dell'elenco: le esclusioni registrate restano quelle date
    assert manager.get_stats()["index"]["exclusions"] == []


def test_una_sorgente_dentro_una_cartella_nascosta_si_indicizza(tmp_path):
    # ~/.config/qualcosa: conta il percorso RELATIVO alla sorgente
    folder = _vault(tmp_path / ".config" / "appunti", "Qualcosa")
    assert ".config" in folder.parts
    found = [p.relative_to(folder).as_posix() for p in list_files(str(folder), [".md"], True, [])]
    assert found == VISIBLE
    manager, _ = _index(folder, exclude=[])
    assert _files(manager.vector_store.collection) == VISIBLE


def test_il_conteggio_del_pannello_e_l_indicizzazione_usano_la_stessa_regola(tmp_path):
    from rag import LocalFolderAdapter

    folder = _vault(tmp_path)
    (folder / ".obsidian").mkdir()
    _note(folder, ".obsidian/workspace.md")
    _note(folder, "templates/modello.md")
    serie = default_exclusions(str(folder))
    assert serie == [".obsidian", "templates", ".trash", ".archive"]
    counted = [p.relative_to(folder).as_posix() for p in list_files(str(folder), [".md"], True, serie)]
    adapter = LocalFolderAdapter({"folder_path": str(folder), "extensions": [".md"], "recursive": True})
    assert counted == sorted(adapter.file_stats()) == VISIBLE


# ============================================================================
# A2. Il campo: che cosa accetta e che cosa rifiuta
# ============================================================================

def test_il_campo_accetta_nomi_e_pezzi_di_percorso():
    patterns, errors = parse_exclusions("_demo\nExcalidraw\nlogseq/bak\n  Cartella con spazi  \n")
    assert errors == []
    assert patterns == ["_demo", "Excalidraw", "logseq/bak", "Cartella con spazi"]
    # la barra finale e quella di Windows non fanno differenza
    assert parse_exclusions("logseq/bak/\nlogseq\\version-files") == (["logseq/bak", "logseq/version-files"], [])
    # un campo vuoto vuol dire «nessuna cartella esclusa»
    assert parse_exclusions("") == ([], []) and parse_exclusions("\n\n") == ([], [])
    # quello che c'è oggi negli indici, anche scritto a mano, si mostra e si rilegge com'è
    today = [".obsidian", "templates", ".trash", ".archive", ".claude", ".strumenti", "Excalidraw"]
    assert parse_exclusions(exclusions_text(today)) == (today, [])
    assert exclusions_text(today).splitlines() == today


@pytest.mark.parametrize("text, why", [
    ("/home/gilles/vault/_demo", "percorso assoluto"),
    ("~/vault/_demo", "percorso assoluto"),
    ("C:\\Vault\\_demo", "percorso assoluto"),
    ("../altro_vault", "«..»"),
    ("progetti/../_demo", "«..»"),
    ("./_demo", "«..»"),
    ("_demo\n\nExcalidraw", "è vuota"),
    ("_demo\n   \nExcalidraw", "è vuota"),
    ("_demo\nExcalidraw\n_demo", "doppione"),
    ("_demo\n_demo/", "doppione"),
    ("bozze*", "caratteri jolly"),
    ("nota_?", "caratteri jolly"),
])
def test_il_campo_rifiuta_con_un_messaggio_chiaro(text, why):
    patterns, errors = parse_exclusions(text)
    assert len(errors) == 1 and why in errors[0], errors
    assert errors[0].startswith("riga "), "dice quale riga"


def test_un_elenco_dato_vale_cosi_com_e_e_senza_elenco_valgono_quelle_di_serie(tmp_path):
    folder = _vault(tmp_path)
    (folder / ".obsidian").mkdir()
    assert exclusion_patterns(str(folder)) == [".obsidian", "templates", ".trash", ".archive"]
    assert exclusion_patterns(str(folder), []) == []
    assert exclusion_patterns(str(folder), ["_demo", "_demo"]) == ["_demo"]
    # il tipo scelto a mano nel pannello aggiunge le sue
    assert default_exclusions(str(folder), "logseq")[-2:] == ["logseq/bak", "logseq/version-files"]


# ============================================================================
# A3. Cambiare le esclusioni passa da «Aggiorna», senza ricalcolo
# ============================================================================

def test_aggiungere_e_togliere_una_cartella_esclusa_passa_da_aggiorna_senza_ricalcolo(tmp_path):
    folder = _vault(tmp_path)
    manager, name = _index(folder, exclude=[])
    collection = manager.vector_store.collection
    assert _files(collection) == VISIBLE, "indicizzato da nuovo non contiene niente di nascosto"
    before = _rows(collection)
    already = len(_encoded())

    # «Salva» con «_demo»: dice quanti file usciranno, e non parte niente
    result = manager.set_exclusions(name, ["_demo"])
    assert result["status"] == "saved" and (result["out"], result["incoming"]) == (2, 0)
    assert "2 file usciranno dall'indice e 0 entreranno" in result["message"]
    assert "Non è partito niente" in result["message"]
    assert _rows(collection) == before and len(_encoded()) == already
    assert manager.set_exclusions(name, ["_demo"])["status"] == "same"

    # «Aggiorna»: perde solo i file di _demo, senza «da rifare» e senza embedding
    manager = _new_manager()
    assert manager.get_stats()["index"]["exclusions"] == ["_demo"]
    result = manager.update_index(name)
    assert result["status"] == "done", result
    counts = {k: v for k, v in result["counts"].items() if v}
    assert counts == {"removed": 2, "excluded": 2, "unchanged": 3}
    assert "2 tolti (2 perché ora esclusi o nascosti)" in result["summary"]
    assert "nessun chunk ricalcolato" in result["summary"]
    assert result["computed"] == 0 and len(_encoded()) == already
    after = _rows(manager.vector_store.collection)
    kept = {k: v for k, v in before.items() if not v[0].startswith("_demo/")}
    assert after == kept, "i chunk degli altri file sono quelli di prima: stessi id, stesso vettore"
    stats = manager.get_stats()
    assert stats["document_count"] == 3 and stats["chunk_count"] == len(kept)
    assert stats["index"]["last_update"] == result["summary"]

    # tolgo «_demo»: «Salva» dice che entreranno, «Aggiorna» li rimette come nuovi
    result = manager.set_exclusions(name, [])
    assert (result["out"], result["incoming"]) == (0, 2)
    result = manager.update_index(name)
    assert result["status"] == "done", result
    assert {k: v for k, v in result["counts"].items() if v} == {"new": 2, "unchanged": 3}
    encoded = _encoded()[already:]
    again = _rows(manager.vector_store.collection)
    assert again == before
    assert sorted(encoded) == sorted(v[2] for v in before.values() if v[0].startswith("_demo/"))


def test_un_indice_fatto_prima_con_i_nascosti_li_perde_al_primo_aggiorna(tmp_path, monkeypatch):
    folder = _vault(tmp_path)
    (folder / ".obsidian").mkdir()
    manager, name = _old_index_with_hidden(folder, monkeypatch)
    # com'era con la 1.18.1: le quattro di serie registrate, e i nascosti dentro
    assert manager.get_stats()["index"]["exclusions"] == [".obsidian", "templates", ".trash", ".archive"]
    assert _files(manager.vector_store.collection) == sorted(VISIBLE + HIDDEN)
    before = _rows(manager.vector_store.collection)
    already = len(_encoded())

    manager = _new_manager()
    result = manager.update_index(name)
    assert result["status"] == "done", result   # niente «da rifare»
    counts = {k: v for k, v in result["counts"].items() if v}
    assert counts == {"removed": 4, "excluded": 4, "unchanged": 5}
    assert "4 tolti (4 perché ora esclusi o nascosti)" in result["message"]
    assert result["computed"] == 0 and len(_encoded()) == already
    after = _rows(manager.vector_store.collection)
    assert sorted({v[0] for v in after.values()}) == VISIBLE
    assert after == {k: v for k, v in before.items() if v[0] in VISIBLE}
    # il secondo «Aggiorna» non trova più niente
    assert manager.update_index(name)["status"] == "nothing"


def test_tante_cartelle_escluse_insieme_non_fanno_scattare_la_domanda_sul_disco_staccato(tmp_path):
    # più della metà dei file esce perché esclusa: sul disco ci sono, non si chiede conferma
    folder = _vault(tmp_path)
    manager, name = _index(folder, exclude=[])
    assert manager.set_exclusions(name, ["_demo", "progetti"])["out"] == 3
    result = manager.update_index(name)
    assert result["status"] == "done", result
    assert result["counts"]["removed"] == result["counts"]["excluded"] == 3
    # i file spariti davvero, invece, la fanno scattare ancora
    for rel in ("nota_0.md", "nota_1.md"):
        (folder / rel).unlink()
    result = manager.update_index(name)
    assert result["status"] == "confirm" and result["counts"]["excluded"] == 0


def test_da_rifare_resta_per_chunk_estensioni_sottocartelle_e_modello_non_per_le_esclusioni(tmp_path):
    from rag import LocalFolderAdapter, TextChunker

    folder = _vault(tmp_path)
    manager, name = _index(folder, exclude=[])
    info = manager.get_stats()["index"]

    def adapter(**extra):
        return LocalFolderAdapter({"folder_path": str(folder), "extensions": [".md"], "recursive": True, **extra})

    assert index_info.rebuild_reasons(info, {**info, "exclusions": ["_demo", "Excalidraw"]}) == []
    assert manager.update_index(name, adapter=adapter(exclude_patterns=["_demo"]))["status"] == "nothing"
    for kwargs, reason in (
        ({"chunker": TextChunker(chunk_size=400, chunk_overlap=50)}, "la dimensione dei chunk"),
        ({"chunker": TextChunker(chunk_size=200, chunk_overlap=0)}, "la sovrapposizione"),
        ({"adapter": adapter(extensions=[".md", ".txt"])}, "le estensioni"),
        ({"adapter": adapter(recursive=False)}, "le sottocartelle"),
    ):
        result = manager.update_index(name, **kwargs)
        assert result["status"] == "rebuild" and reason in result["reasons"][0], result
    # la cartella diventa un vault Obsidian: valgono le esclusioni registrate, non si rifà
    (folder / ".obsidian").mkdir()
    _note(folder, "templates/modello.md")
    result = _new_manager().update_index(name)
    assert result["status"] == "done" and result["counts"]["new"] == 1, "«templates» non è fra le registrate"


def test_una_ripresa_non_si_rifiuta_perche_la_cartella_e_diventata_un_vault(tmp_path, monkeypatch):
    folder, name = _interrupted_first_indexing(tmp_path, monkeypatch)
    manager = _new_manager()
    [item] = manager.list_interrupted()
    (folder / ".obsidian").mkdir()
    result = manager.resume_index(item["name"])
    assert result["status"] == "done", result
    assert manager.get_stats()["document_count"] == 8


def test_salva_non_tocca_un_indice_da_rifare_ne_le_wiki(tmp_path, monkeypatch):
    from rag import embeddings

    folder = _vault(tmp_path)
    manager, name = _index(folder, exclude=[])
    with monkeypatch.context() as patch:
        patch.setattr(embeddings, "EMBEDDING_MODEL_TAG", "modello/nuovo-finto")
        stale = _new_manager()
        assert stale.set_exclusions(name, ["_demo"])["status"] == "saved"
        [entry] = stale.list_indexes()
        # il modello con cui è fatto l'indice resta registrato: è ancora «da rifare»
        assert entry["stale"] is True and entry["info"]["exclusions"] == ["_demo"]
    manager = _new_manager()
    [entry] = manager.list_indexes()
    assert entry["stale"] is False and manager.exclusions_of(entry) == ["_demo"]
    assert manager.set_exclusions("kb_che_non_esiste", ["x"])["status"] == "error"
    with manager.vector_store.working(name):
        assert manager.set_exclusions(name, ["altro"])["status"] == "busy"


def test_i_testi_della_riga_dopo_salva_e_del_riepilogo():
    saved = index_info.exclusions_saved_text
    assert saved("Ferrolago", {"out": 13, "incoming": 0}) == (
        "✅ Cartelle escluse di «Ferrolago» salvate. Al prossimo «🔄 Aggiorna» 13 file usciranno "
        "dall'indice e 0 entreranno. Non è partito niente: premi «🔄 Aggiorna» quando vuoi."
    )
    assert "1 file uscirà dall'indice e 1 entrerà" in saved("X", {"out": 1, "incoming": 1})
    assert "non cambia nessun file" in saved("X", {"out": 0, "incoming": 0})
    assert "Valgono dal prossimo" in saved("X", {"out": None, "incoming": None})
    found = index_info.found_text
    assert found({"new": 3, "changed": 5, "removed": 93, "excluded": 85, "unchanged": 2806}) == (
        "3 nuovi, 5 cambiati, 93 tolti (85 perché ora esclusi o nascosti), 2.806 invariati"
    )
    assert found({"removed": 1, "excluded": 1}) == (
        "0 nuovi, 0 cambiati, 1 tolto (1 perché ora escluso o nascosto), 0 invariati"
    )
    assert found({"removed": 2}) == "0 nuovi, 0 cambiati, 2 tolti, 0 invariati"


# ============================================================================
# Nell'app: il campo nell'indice in uso e nella sorgente nuova
# ============================================================================

def _area(at, label="Cartelle escluse"):
    return [t for t in at.sidebar.text_area if t.label == label]


def _button(at, label):
    return next((b for b in at.sidebar.button if b.label == label), None)


def _box(at):
    return next(e for e in at.sidebar.expander if e.label == "📂 Cartelle escluse")


def _errors(at):
    return "\n".join(e.value for e in at.sidebar.error)


def test_nell_app_il_campo_dell_indice_in_uso_salva_dice_i_file_e_aggiorna_li_toglie(monkeypatch, tmp_path):
    folder = _vault(tmp_path)
    indexed, name = _index(folder, exclude=["archivio"])
    chunks = indexed.get_stats()["chunk_count"]
    _restart()

    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    [field] = _area(at)
    assert field.value == "archivio", "l'elenco registrato con l'indice, così com'è"
    assert _box(at).proto.expanded is False, "fra le azioni poco in vista: chiuso"

    # un valore rifiutato: lo dice, e «Salva» non salva
    field.set_value("archivio\n/home/gilles/_demo\n..").run()
    assert not at.exception, at.exception
    assert "riga 2, «/home/gilles/_demo»: è un percorso assoluto" in _errors(at)
    assert "riga 3, «..»" in _errors(at)
    # finché c'è qualcosa di non salvato il riquadro resta aperto, se no gli errori non si vedono
    assert _box(at).proto.expanded is True
    _button(at, "💾 Salva").click().run()
    assert _new_manager().list_indexes()[0]["info"]["exclusions"] == ["archivio"]

    # un valore buono: la riga dice i file, e non è partito niente
    [field] = _area(at)
    field.set_value("archivio\n_demo").run()
    _button(at, "💾 Salva").click().run()
    assert not at.exception, at.exception
    side = _sidebar_text(at)
    assert "Cartelle escluse di «Vault_Prova» salvate" in side
    assert "2 file usciranno dall'indice e 0 entreranno" in side and "Non è partito niente" in side
    check = _new_manager()
    assert check.list_indexes()[0]["info"]["exclusions"] == ["archivio", "_demo"]
    assert check.get_stats()["chunk_count"] == chunks
    [field] = _area(at)
    assert field.value == "archivio\n_demo"
    assert _box(at).proto.expanded is False

    # «Aggiorna»: il riepilogo dice quanti sono usciti perché esclusi
    next(b for b in at.sidebar.button if b.key == "kb_index_update").click().run()
    assert not at.exception, at.exception
    side = _sidebar_text(at)
    assert "2 tolti (2 perché ora esclusi o nascosti)" in side and "nessun chunk ricalcolato" in side
    assert "salvate" not in side, "la riga di «Salva» ha fatto il suo"
    assert _files(_new_manager().vector_store.collection) == [p for p in VISIBLE if not p.startswith("_demo/")]


def test_nell_app_la_sorgente_nuova_propone_quelle_di_serie_e_il_numero_segue_il_campo(monkeypatch, tmp_path):
    folder = _vault(tmp_path)
    (folder / ".obsidian").mkdir()
    _note(folder, "templates/modello.md")
    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    source = next(s for s in at.sidebar.selectbox if s.label in ("Seleziona sorgente", "Tipo sorgente"))
    source.set_value(next(o for o in source.options if "Obsidian" in o)).run()
    next(t for t in at.sidebar.text_input if t.label.startswith("Percorso")).set_value(str(folder)).run()
    assert not at.exception, at.exception

    [field] = _area(at)
    assert field.value == ".obsidian\ntemplates\n.trash\n.archive"
    assert "5 file trovati" in _sidebar_text(at), "senza i nascosti e senza templates/"
    assert "quelle di serie" in _sidebar_text(at)

    field.set_value(".obsidian\ntemplates\n.trash\n.archive\n_demo").run()
    assert "3 file trovati" in _sidebar_text(at)
    [field] = _area(at)
    field.set_value("_demo").run()
    assert "4 file trovati" in _sidebar_text(at), "tolto «templates» dall'elenco, il suo file entra"

    # un valore rifiutato ferma l'indicizzazione
    [field] = _area(at)
    field.set_value("_demo\n_demo").run()
    assert "c'è già (doppione)" in _errors(at)
    _button(at, "🔄 Indicizza Vault Obsidian").click().run()
    assert "Prima correggi le cartelle escluse" in _errors(at)
    assert _new_manager().list_indexes() == []

    # si indicizza con l'elenco del campo, che resta registrato con l'indice
    [field] = _area(at)
    field.set_value("_demo").run()
    _button(at, "🔄 Indicizza Vault Obsidian").click().run()
    assert not at.exception, at.exception
    manager = _new_manager()
    assert manager.get_stats()["index"]["exclusions"] == ["_demo"]
    assert _files(manager.vector_store.collection) == ["nota_0.md", "nota_1.md", "progetti/piano.md", "templates/modello.md"]


def test_nell_app_una_cartella_con_un_indice_si_riapre_con_le_sue_esclusioni(monkeypatch, tmp_path):
    # le esclusioni scritte a mano (o dal campo) non tornano a quelle di serie
    folder = _vault(tmp_path)
    (folder / ".obsidian").mkdir()
    registered = [".obsidian", "templates", ".trash", ".archive", "_demo"]
    indexed, name = _index(folder, exclude=registered)
    other = _vault(tmp_path, "Altro_Vault")
    (other / ".obsidian").mkdir()
    _restart()

    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    source = next(s for s in at.sidebar.selectbox if s.label in ("Seleziona sorgente", "Tipo sorgente"))
    source.set_value(next(o for o in source.options if "Obsidian" in o)).run()
    path = next(t for t in at.sidebar.text_input if t.label.startswith("Percorso"))
    path.set_value(str(folder)).run()
    assert not at.exception, at.exception
    fields = _area(at)
    assert len(fields) == 2, "quello dell'indice in uso e quello della sorgente nuova"
    assert all(f.value == "\n".join(registered) for f in fields)
    side = _sidebar_text(at)
    assert "quelle registrate con l'indice di «Vault_Prova»" in side
    assert "3 file trovati" in side

    # rifatto da qui, l'indice tiene le sue esclusioni
    _button(at, "🔄 Indicizza Vault Obsidian").click().run()
    assert not at.exception, at.exception
    manager = _new_manager()
    assert manager.get_stats()["index"]["exclusions"] == registered
    assert not any(p.startswith("_demo/") for p in _files(manager.vector_store.collection))

    # un'altra cartella, senza indice: quelle di serie
    path = next(t for t in at.sidebar.text_input if t.label.startswith("Percorso"))
    path.set_value(str(other)).run()
    new_field = _area(at)[-1]
    assert new_field.value == ".obsidian\ntemplates\n.trash\n.archive"
    assert "5 file trovati" in _sidebar_text(at)
