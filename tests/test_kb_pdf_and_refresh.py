# tests/test_kb_pdf_and_refresh.py
# DeepAiUG v1.19.1 — giro 17: i PDF senza testo, e la sorgente nuova che aggiorna.
# ============================================================================
# Fino alla 1.19.0 un PDF di sole immagini (una scansione) non entrava
# nell'indice e non veniva contato da nessuna parte; e il pulsante di
# «Indicizza una sorgente nuova», su una cartella che aveva già un indice, lo
# rifaceva sempre per intero.
# Qui:
#   A   i tre tipi di PDF (con il testo, senza, non letto) e i soli spazi; il
#       riepilogo con i nomi e con «e altri N»; la riga che resta sotto le
#       statistiche e che sparisce; l'indice fatto prima, senza il dato;
#   B   il pulsante della sorgente nuova: stessi parametri (aggiorna, nessun
#       embedding), una nota cambiata e una cartella esclusa in più, la
#       dimensione dei chunk diversa (rifà e dice perché), la wiki, l'indice
#       senza i dati registrati.
# Modello FINTO che ricorda i testi di cui calcola l'embedding, ChromaDB vero
# in cartelle temporanee (tests/conftest.py), PDF costruiti nel test
# (tests/pdf_di_prova.py), niente rete.
# ============================================================================

import os

import pytest

from rag import index_info
from rag.adapters.local_folder import PDF_NO_TEXT, PDF_UNREADABLE
from tests.pdf_di_prova import pdf_con_testo, pdf_rovinato, pdf_scansione, pdf_soli_spazi
from tests.test_kb_index_visible import _app, _restart, _sidebar_text  # noqa: F401
from tests.test_kb_incremental import SpyHelper, _encoded, _note, fake_model  # noqa: F401
from tests.test_kb_exclusions import _button, _files, _index, _manager, _rows
from tests.test_kb_more_indexes import _new_manager

WITH_PDF = (".md", ".pdf")


def _four_files(tmp_path, name="Cartella_Prova"):
    """La cartella del criterio: una nota, un PDF con il testo, una scansione, un PDF rovinato."""
    folder = tmp_path / name
    _note(folder, "nota.md")
    pdf_con_testo(folder / "verbale_con_testo.pdf")
    pdf_scansione(folder / "verbale_scansione.pdf")
    pdf_rovinato(folder / "verbale_rovinato.pdf")
    return folder


def _info(manager=None):
    return (manager or _new_manager()).get_stats()["index"]


def _strip_pdf_fields(manager, name):
    """Riporta i dati dell'indice a come li scriveva la 1.19.0: senza i campi dei PDF."""
    store = manager.vector_store
    info = {k: v for k, v in store.read_info(name).items() if k not in index_info.PDF_FIELDS}
    assert store.write_info(store.open_index(name), info)
    assert not any(k in store.read_info(name) for k in index_info.PDF_FIELDS)


# ============================================================================
# A. I PDF senza testo si vedono
# ============================================================================

def test_i_tre_tipi_di_pdf_e_i_soli_spazi(tmp_path):
    from rag import LocalFolderAdapter

    folder = _four_files(tmp_path)
    pdf_soli_spazi(folder / "sotto" / "soli_spazi.pdf")
    adapter = LocalFolderAdapter({"folder_path": str(folder), "extensions": list(WITH_PDF)})
    documents = adapter.load_documents()
    assert sorted(d.metadata["rel_path"] for d in documents) == ["nota.md", "verbale_con_testo.pdf"]
    text = next(d.content for d in documents if d.metadata["rel_path"].endswith(".pdf"))
    assert "zaffiroquarantadue" in text
    # i soli spazi sono «senza testo», come per i PDF allegati a un messaggio
    assert adapter.pdf_problems == {
        "verbale_scansione.pdf": PDF_NO_TEXT,
        "sotto/soli_spazi.pdf": PDF_NO_TEXT,
        "verbale_rovinato.pdf": PDF_UNREADABLE,
    }
    # un PDF rifatto con il testo esce dall'elenco
    pdf_con_testo(folder / "verbale_scansione.pdf")
    assert adapter.load_file(folder / "verbale_scansione.pdf") is not None
    assert "verbale_scansione.pdf" not in adapter.pdf_problems


def test_la_cartella_con_i_quattro_file_e_la_scansione_sostituita(tmp_path):
    folder = _four_files(tmp_path)
    manager, name = _index(folder, extensions=WITH_PDF)
    info = _info(manager)
    assert manager.get_stats()["document_count"] == 2
    assert _files(manager.vector_store.collection) == ["nota.md", "verbale_con_testo.pdf"]
    assert info["pdf_no_text"] == 1 and info["pdf_no_text_names"] == ["verbale_scansione.pdf"]
    assert info["pdf_unreadable"] == 1 and info["pdf_unreadable_names"] == ["verbale_rovinato.pdf"]
    assert index_info.pdf_counts_text(info) == "1 PDF senza testo, non indicizzato · 1 PDF non letto"
    notice = index_info.pdf_notice(info)
    assert "1 PDF senza testo, non indicizzato: verbale_scansione.pdf." in notice
    assert "riconoscimento del testo (OCR)" in notice
    assert "1 PDF non letto (rovinato o protetto): verbale_rovinato.pdf." in notice

    # «Aggiorna» senza che sia cambiato niente: lo ridice, e l'elenco resta
    again = _new_manager().update_index(name)
    assert again["status"] == "nothing" and again["pdf_notice"] == notice
    assert _info()["pdf_no_text_names"] == ["verbale_scansione.pdf"]

    # la scansione sostituita con quella con il testo riconosciuto: è «nuova», e la riga sparisce
    pdf_con_testo(folder / "verbale_scansione.pdf", "Verbale 4471 passato dal riconoscimento del testo.")
    result = _new_manager().update_index(name)
    assert result["status"] == "done"
    assert result["counts"]["new"] == 1 and result["counts"]["changed"] == 0
    assert result["summary"].startswith("1 nuovo, 0 cambiati, 0 tolti, 2 invariati")
    after = _info()
    assert "pdf_no_text" not in after and "pdf_no_text_names" not in after
    assert after["pdf_unreadable"] == 1
    assert index_info.pdf_counts_text(after) == "1 PDF non letto"
    assert "senza testo" not in result["pdf_notice"] and "verbale_rovinato.pdf" in result["pdf_notice"]
    assert after["documents"] == 3


def test_senza_pdf_fra_le_estensioni_nessun_avviso(tmp_path):
    folder = _four_files(tmp_path)
    manager, name = _index(folder)  # solo .md
    info = _info(manager)
    assert manager.get_stats()["document_count"] == 1
    assert not any(k in info for k in index_info.PDF_FIELDS)
    assert index_info.pdf_notice(info) is None and index_info.pdf_counts_text(info) is None
    assert _new_manager().update_index(name)["pdf_notice"] is None


def test_i_file_di_testo_vuoti_restano_senza_avviso_e_i_soli_spazi_non_sono_un_documento(tmp_path):
    folder = tmp_path / "Cartella_Prova"
    _note(folder, "nota.md")
    (folder / "vuota.md").write_text("", encoding="utf-8")
    pdf_soli_spazi(folder / "soli_spazi.pdf")
    manager, _ = _index(folder, extensions=WITH_PDF)
    info = _info(manager)
    # fino alla 1.19.0 il PDF di soli spazi passava come documento senza chunk
    assert manager.get_stats()["document_count"] == 1
    assert info["pdf_no_text_names"] == ["soli_spazi.pdf"]
    assert "vuota.md" not in index_info.pdf_notice(info)
    assert "pdf_unreadable" not in info


def test_un_indice_fatto_prima_si_apre_senza_la_riga_che_compare_al_primo_aggiorna(tmp_path):
    folder = _four_files(tmp_path)
    manager, name = _index(folder, extensions=WITH_PDF)
    _strip_pdf_fields(manager, name)
    before = _info()
    rows = _rows(_new_manager().vector_store.collection)

    check = _new_manager()
    [entry] = check.list_indexes()
    assert index_info.pdf_counts_text(entry["info"]) is None
    assert check.get_stats()["document_count"] == 2

    # nessun file da scrivere: l'aggiornamento registra solo l'elenco dei PDF
    result = _new_manager().update_index(name)
    assert result["status"] == "nothing"
    assert "verbale_scansione.pdf" in result["pdf_notice"]
    after = _info()
    assert after["pdf_no_text"] == 1 and after["pdf_unreadable"] == 1
    assert {k: v for k, v in after.items() if k not in index_info.PDF_FIELDS} == before
    assert _rows(_new_manager().vector_store.collection) == rows
    assert _encoded() and len(_encoded()) == len(rows), "nessun embedding oltre quelli della prima volta"


def test_le_scansioni_tolte_dalla_cartella_tolgono_la_riga(tmp_path):
    folder = _four_files(tmp_path)
    _, name = _index(folder, extensions=WITH_PDF)
    (folder / "verbale_scansione.pdf").unlink()
    (folder / "verbale_rovinato.pdf").unlink()
    result = _new_manager().update_index(name)
    assert result["status"] == "nothing" and result["pdf_notice"] is None
    assert result["pdf_changed"] is True, "l'elenco registrato è cambiato: chi disegna deve saperlo"
    assert not any(k in _info() for k in index_info.PDF_FIELDS)
    assert _new_manager().update_index(name)["pdf_changed"] is False


def test_il_riepilogo_dice_i_primi_dieci_nomi_e_poi_quanti_altri(tmp_path):
    names = [f"scansione_{i:02d}.pdf" for i in range(12)]
    fields = index_info.pdf_fields({"no_text": list(reversed(names)), "unreadable": []})
    assert fields["pdf_no_text"] == 12 and fields["pdf_no_text_names"] == names
    assert fields["pdf_unreadable"] is None and fields["pdf_unreadable_names"] is None
    notice = index_info.pdf_notice(fields)
    assert notice.startswith("⚠️ 12 PDF senza testo, non indicizzati: scansione_00.pdf, ")
    assert "scansione_09.pdf e altri 2. " in notice and "scansione_10.pdf" not in notice
    assert "non letti" not in notice
    assert index_info.pdf_counts_text(fields) == "12 PDF senza testo, non indicizzati"
    # undici: «e altro 1»
    eleven = index_info.pdf_fields({"unreadable": names[:11]})
    assert "11 PDF non letti (rovinati o protetti): " in index_info.pdf_notice(eleven)
    assert index_info.pdf_notice(eleven).endswith("scansione_09.pdf e altro 1.")
    # tanti: il numero è quello vero, i nomi registrati si fermano a PDF_NAMES_KEPT
    many = index_info.pdf_fields({"no_text": [f"s_{i:04d}.pdf" for i in range(1500)]})
    assert many["pdf_no_text"] == 1500 and len(many["pdf_no_text_names"]) == index_info.PDF_NAMES_KEPT
    assert "1.500 PDF senza testo" in index_info.pdf_notice(many) and "e altri 1.490." in index_info.pdf_notice(many)
    # passano dai metadati di ChromaDB e tornano uguali
    back = index_info.from_metadata(index_info.to_metadata(fields))
    assert back == {k: v for k, v in fields.items() if v is not None}
    assert index_info.pdf_notice({}) is None and index_info.pdf_counts_text(None) is None


def test_nell_indice_vero_il_numero_e_i_nomi_con_dodici_scansioni(tmp_path):
    folder = tmp_path / "Scansioni"
    _note(folder, "nota.md")
    for i in range(12):
        pdf_scansione(folder / "archivio" / f"scansione_{i:02d}.pdf", shade=100 + i)
    manager, _ = _index(folder, extensions=WITH_PDF)
    info = _info(manager)
    assert info["pdf_no_text"] == 12
    assert info["pdf_no_text_names"][0] == "archivio/scansione_00.pdf"
    assert "archivio/scansione_09.pdf e altri 2." in index_info.pdf_notice(info)


def _pdf_box(at):
    return [e for e in at.sidebar.expander if "PDF" in e.label]


def test_nell_app_l_avviso_nel_riepilogo_e_la_riga_sotto_le_statistiche(monkeypatch, tmp_path):
    folder = _four_files(tmp_path)
    # senza wiki_sources.yaml: il menu è «Tipo sorgente», con «Cartella Locale»
    monkeypatch.setattr("ui.sidebar.knowledge_base.load_wiki_config", lambda: None)
    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True, kb_chunk_size=400, kb_chunk_overlap=50)
    source = next(s for s in at.sidebar.selectbox if s.label == "Tipo sorgente")
    source.set_value(next(o for o in source.options if "Cartella Locale" in o)).run()
    next(t for t in at.sidebar.text_input if t.label == "Percorso cartella").set_value(str(folder)).run()
    assert not at.exception, at.exception
    next(c for c in at.sidebar.checkbox if c.label == ".pdf").set_value(True).run()
    _button(at, "🔄 Indicizza Documenti").click().run()
    assert not at.exception, at.exception

    side = _sidebar_text(at)
    assert "Indicizzazione completata: 2 documenti" in side
    assert "1 PDF senza testo, non indicizzato: verbale_scansione.pdf." in side
    assert "1 PDF non letto (rovinato o protetto): verbale_rovinato.pdf." in side
    [box] = _pdf_box(at)
    assert box.label == "⚠️ 1 PDF senza testo, non indicizzato · 1 PDF non letto"
    assert box.proto.expanded is False
    inside = "\n".join(c.value for c in box.caption)
    assert "`verbale_scansione.pdf`" in inside and "`verbale_rovinato.pdf`" in inside
    assert "riconoscimento del testo (OCR)" in inside

    # al giro dopo l'avviso che passa non c'è più, la riga resta
    at.run()
    assert "non indicizzato: verbale_scansione.pdf" not in _sidebar_text(at)
    assert len(_pdf_box(at)) == 1

    # la scansione sostituita, poi «Aggiorna»: la riga del senza testo sparisce
    pdf_con_testo(folder / "verbale_scansione.pdf", "Verbale 4471 passato dal riconoscimento del testo.")
    next(b for b in at.sidebar.button if b.key == "kb_index_update").click().run()
    assert not at.exception, at.exception
    side = _sidebar_text(at)
    assert "1 nuovo, 0 cambiati, 0 tolti, 2 invariati" in side
    assert "senza testo" not in side
    [box] = _pdf_box(at)
    assert box.label == "⚠️ 1 PDF non letto"


# ============================================================================
# B. Il pulsante della sorgente nuova, su una cartella che ha già un indice
# ============================================================================

def _ferrolago(tmp_path, name="Ferrolago_Copia"):
    """Una piccola officina: note, una cartella _demo, una sottocartella."""
    folder = tmp_path / name
    for i, rel in enumerate([
        "procedure/fermo-linea.md", "procedure/cambio-utensile.md", "eventi/2025-04-fermo.md",
        "macchine/transfer.md", "_demo/mail.md", "_demo/verifica.md",
    ]):
        _note(folder, rel, word=f"officina{i}x")
    return folder


def _adapter(folder, exclude=(), extensions=(".md",)):
    from rag import LocalFolderAdapter

    return LocalFolderAdapter({
        "folder_path": str(folder), "extensions": list(extensions), "recursive": True,
        "exclude_patterns": list(exclude),
    })


def _refresh(folder, chunk_size=200, chunk_overlap=50, **adapter_kwargs):
    from rag import TextChunker

    manager = _new_manager()
    chunker = TextChunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    return manager, manager.refresh_source(_adapter(folder, **adapter_kwargs), chunker)


def _wanted(chunk_size=200, chunk_overlap=50, extensions=(".md",), recursive=True):
    return {"chunk_size": chunk_size, "chunk_overlap": chunk_overlap,
            "extensions": list(extensions), "recursive": recursive}


def test_la_sorgente_nuova_con_gli_stessi_parametri_aggiorna_senza_nessun_embedding(tmp_path):
    folder = _ferrolago(tmp_path)
    first, name = _index(folder, exclude=[])
    rows = _rows(first.vector_store.collection)
    at = _info(first)["at"]
    SpyHelper.texts.clear()

    plan = _new_manager().new_source_plan(str(folder), _wanted())
    assert plan["mode"] == "update" and plan["reasons"] == [] and plan["entry"]["name"] == name
    manager, result = _refresh(folder)
    assert result["status"] == "nothing" and result["name"] == name
    assert "Niente da aggiornare: 6 file invariati" in result["message"]
    assert _encoded() == [], "nessun embedding calcolato"
    assert _rows(_new_manager().vector_store.collection) == rows, "gli id e i vettori sono quelli di prima"
    assert _info()["at"] == at
    assert [e["name"] for e in manager.list_indexes()] == [name], "nessun doppione"


def test_la_sorgente_nuova_dopo_una_nota_cambiata_e_una_cartella_esclusa_in_piu(tmp_path):
    folder = _ferrolago(tmp_path)
    first, name = _index(folder, exclude=[])
    rows = _rows(first.vector_store.collection)
    SpyHelper.texts.clear()

    changed = _note(folder, "macchine/transfer.md", word="rifatta")
    os.utime(changed, ns=(changed.stat().st_atime_ns, changed.stat().st_mtime_ns + 5_000_000_000))
    manager, result = _refresh(folder, exclude=["_demo"])
    assert result["status"] == "done"
    assert result["summary"].startswith(
        "0 nuovi, 1 cambiato, 2 tolti (2 perché ora esclusi o nascosti), 3 invariati"
    )
    # ricalcolata solo la nota: gli embedding sono quelli dei suoi chunk
    after = _rows(_new_manager().vector_store.collection)
    note_texts = {text for rel, _, text, _ in after.values() if rel == "macchine/transfer.md"}
    assert set(_encoded()) == note_texts and result["computed"] == len(note_texts)
    assert not any(rel.startswith("_demo/") for rel, *_ in after.values())
    # i file non toccati hanno gli stessi id e gli stessi vettori
    kept = {i: row for i, row in rows.items() if row[0] not in ("macchine/transfer.md",) and not row[0].startswith("_demo/")}
    assert {i: after[i] for i in kept} == kept
    # le cartelle escluse scritte nel campo sono registrate con l'indice
    assert _info()["exclusions"] == ["_demo"]
    assert "last_update" in _info()


def test_la_sorgente_nuova_con_i_chunk_diversi_rifa_e_dice_perche(tmp_path):
    folder = _ferrolago(tmp_path)
    first, name = _index(folder, exclude=[])
    count = first.get_stats()["chunk_count"]
    SpyHelper.texts.clear()

    plan = _new_manager().new_source_plan(str(folder), _wanted(chunk_size=300))
    assert plan["mode"] == "rebuild"
    assert plan["reasons"] == ["la dimensione dei chunk (era 200, ora 300)"]
    entries = _new_manager().list_indexes()
    key = index_info.source_key("local", str(folder))
    note = index_info.new_source_note(entries, "local", key, 300, 50, plan=plan, estimate="circa 12 chunk, ~5 sec")
    assert "«Ferrolago_Copia» ha già un indice" in note
    assert ("verrà rifatto, perché è cambiato: la dimensione dei chunk (era 200, ora 300). "
            "Stima: circa 12 chunk, ~5 sec. Quello di adesso resta") in note
    assert "Quello di adesso resta finché il nuovo non è completo." in note

    manager, result = _refresh(folder, chunk_size=300)
    assert result["status"] == "full", "non aggiorna: chi chiama indicizza per intero"
    assert _encoded() == [] and _new_manager().get_stats()["chunk_count"] == count
    # e l'indicizzazione per intero lo rifà con i chunk nuovi
    from rag import TextChunker

    rebuild = _new_manager()
    rebuild.set_chunker(TextChunker(chunk_size=300, chunk_overlap=50))
    rebuild.set_adapter(_adapter(folder))
    assert rebuild.index_documents()
    assert _info()["chunk_size"] == 300 and len(_encoded()) == _new_manager().get_stats()["chunk_count"]


def test_la_riga_prima_del_pulsante_dice_quale_delle_due_cose(tmp_path):
    folder = _ferrolago(tmp_path)
    _index(folder, exclude=[])
    manager = _new_manager()
    entries = manager.list_indexes()
    key = index_info.source_key("local", str(folder))
    update = manager.new_source_plan(str(folder), _wanted())
    note = index_info.new_source_note(entries, "local", key, 200, 50, plan=update)
    assert "ha già un indice" in note and "verrà aggiornato, solo i file cambiati" in note
    assert "rifatto" not in note
    # più cose diverse insieme: le dice tutte
    plan = manager.new_source_plan(str(folder), _wanted(chunk_overlap=0, extensions=(".md", ".pdf"), recursive=False))
    assert plan["mode"] == "rebuild" and len(plan["reasons"]) == 3
    note = index_info.new_source_note(entries, "local", key, 200, 0, plan=plan)
    assert "la sovrapposizione (era 50, ora 0)" in note and "le estensioni" in note and "le sottocartelle" in note
    # le cartelle escluse diverse non sono un motivo per rifare
    assert manager.new_source_plan(str(folder), {**_wanted(), "exclusions": ["_demo"]})["mode"] == "update"
    # una cartella senza indice
    other = index_info.source_key("local", str(tmp_path / "Altra"))
    assert manager.new_source_plan(str(tmp_path / "Altra"), _wanted())["mode"] == "new"
    assert "non ha ancora un indice" in index_info.new_source_note(entries, "local", other, 200, 50)


def test_le_wiki_si_rifanno_come_prima():
    key = index_info.source_key("mediawiki", "https://wiki.example.com", "/w/api.php")
    entry = {"name": index_info.collection_name("mediawiki", key), "info": {
        "source": "https://wiki.example.com", "source_type": "mediawiki", "key": key,
        "chunk_size": 1200, "chunk_overlap": 200, "at": "2026-12-08T10:00:00",
    }}
    plan = index_info.new_source_plan(entry, _wanted(1200, 200))
    assert plan == {"mode": "rebuild", "reasons": []}
    # la riga è quella di prima della 1.19.1
    note = index_info.new_source_note([entry], "mediawiki", key, 1200, 200)
    assert note == ("ℹ️ «wiki.example.com» ha già un indice del 08/12: verrà rifatto. "
                    "Quello di adesso resta finché il nuovo non è completo.")
    assert "con chunk 800/200 (ora è 1200/200)" in index_info.new_source_note([entry], "mediawiki", key, 800, 200)


def test_un_indice_senza_i_dati_registrati_si_rifa(tmp_path):
    folder = _ferrolago(tmp_path)
    first, name = _index(folder, exclude=[])
    # come un indice della 1.16.3: senza estensioni, esclusioni e sottocartelle
    store = first.vector_store
    old = {k: v for k, v in store.read_info(name).items() if k not in ("extensions", "exclusions", "recursive")}
    assert store.write_info(store.open_index(name), old)
    SpyHelper.texts.clear()

    plan = _new_manager().new_source_plan(str(folder), _wanted())
    assert plan["mode"] == "rebuild" and plan["reasons"] == []
    assert "prima della versione 1.17.0" in plan["why"]
    note = index_info.new_source_note(
        _new_manager().list_indexes(), "local", index_info.source_key("local", str(folder)), 200, 50, plan=plan
    )
    assert "verrà rifatto, perché è stato costruito prima della versione 1.17.0" in note
    _, result = _refresh(folder)
    assert result["status"] == "full" and _encoded() == []


def test_un_altro_modello_o_un_indicizzazione_a_meta_fanno_rifare():
    info = {"source": "/tmp/x", "source_type": "local", "chunk_size": 200, "chunk_overlap": 50,
            "extensions": [".md"], "recursive": True}
    stale = {"name": "kb_local_x", "info": info, "stale": True, "embedding_model": "intfloat/multilingual-e5-small"}
    plan = index_info.new_source_plan(stale, _wanted(), "BAAI/bge-m3")
    assert plan["mode"] == "rebuild"
    assert plan["reasons"] == ["il modello degli embedding (era multilingual-e5-small, ora bge-m3)"]
    # un'indicizzazione di questa sorgente rimasta a metà: il pulsante riparte da capo, come prima
    fresh = {"name": "kb_local_x", "info": info}
    assert index_info.new_source_plan(fresh, _wanted())["mode"] == "update"
    assert index_info.new_source_plan(fresh, _wanted(), interrupted=True) == {"mode": "rebuild", "reasons": []}
    assert index_info.new_source_plan(None, _wanted()) == {"mode": "new", "reasons": []}


def test_alla_fine_l_indice_aggiornato_e_quello_in_uso(tmp_path):
    folder = _ferrolago(tmp_path)
    _, name = _index(folder, exclude=[])
    other = _ferrolago(tmp_path, "Altra_Officina")
    _, other_name = _index(other, exclude=[])
    assert _new_manager().active_index()["name"] == other_name
    manager, result = _refresh(folder)
    assert result["status"] == "nothing"
    assert _new_manager().active_index()["name"] == name


def test_la_protezione_di_aggiorna_vale_anche_dalla_sorgente_nuova(tmp_path):
    folder = _ferrolago(tmp_path)
    first, name = _index(folder, exclude=[])
    count = first.get_stats()["chunk_count"]
    for rel in ("procedure/fermo-linea.md", "procedure/cambio-utensile.md", "eventi/2025-04-fermo.md", "_demo/mail.md"):
        (folder / rel).unlink()
    _, result = _refresh(folder)
    assert result["status"] == "confirm" and result["name"] == name
    assert "4 file su 6" in result["message"]
    assert _new_manager().get_stats()["chunk_count"] == count, "non ha tolto niente"


def test_nell_app_il_pulsante_della_sorgente_nuova_aggiorna_o_rifa(monkeypatch, tmp_path):
    folder = _ferrolago(tmp_path)
    (folder / ".obsidian").mkdir()
    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True, kb_chunk_size=400, kb_chunk_overlap=50)
    source = next(s for s in at.sidebar.selectbox if s.label in ("Seleziona sorgente", "Tipo sorgente"))
    source.set_value(next(o for o in source.options if "Obsidian" in o)).run()
    next(t for t in at.sidebar.text_input if t.label.startswith("Percorso")).set_value(str(folder)).run()
    _button(at, "🔄 Indicizza Vault Obsidian").click().run()
    assert not at.exception, at.exception
    assert "Indicizzazione completata: 6 documenti" in _sidebar_text(at)
    rows = _rows(_new_manager().vector_store.collection)
    SpyHelper.texts.clear()

    # la stessa cartella, gli stessi parametri: la riga lo dice, e il pulsante aggiorna
    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True, kb_chunk_size=400, kb_chunk_overlap=50)
    source = next(s for s in at.sidebar.selectbox if s.label in ("Seleziona sorgente", "Tipo sorgente"))
    source.set_value(next(o for o in source.options if "Obsidian" in o)).run()
    next(t for t in at.sidebar.text_input if t.label.startswith("Percorso")).set_value(str(folder)).run()
    side = _sidebar_text(at)
    assert "«Ferrolago_Copia» ha già un indice" in side
    assert "verrà aggiornato, solo i file cambiati" in side and "verrà rifatto" not in side
    _button(at, "🔄 Indicizza Vault Obsidian").click().run()
    assert not at.exception, at.exception
    side = _sidebar_text(at)
    assert "Niente da aggiornare: 6 file invariati" in side
    assert _encoded() == [] and _rows(_new_manager().vector_store.collection) == rows

    # una nota cambiata e «_demo» fra le escluse: il riepilogo è quello di «Aggiorna»
    changed = _note(folder, "macchine/transfer.md", word="rifatta")
    os.utime(changed, ns=(changed.stat().st_atime_ns, changed.stat().st_mtime_ns + 5_000_000_000))
    field = [t for t in at.sidebar.text_area if t.label == "Cartelle escluse"][-1]
    field.set_value(field.value + "\n_demo").run()
    _button(at, "🔄 Indicizza Vault Obsidian").click().run()
    assert not at.exception, at.exception
    side = _sidebar_text(at)
    assert "Indice di «Ferrolago_Copia» aggiornato: 0 nuovi, 1 cambiato, 2 tolti (2 perché ora esclusi o nascosti), 3 invariati" in side
    assert _info()["exclusions"][-1] == "_demo"
    assert not any(rel.startswith("_demo/") for rel, *_ in _rows(_new_manager().vector_store.collection).values())

    # la dimensione dei chunk diversa: la riga dice «verrà rifatto» e perché, e l'indice viene rifatto
    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True, kb_chunk_size=400, kb_chunk_overlap=50)
    source = next(s for s in at.sidebar.selectbox if s.label in ("Seleziona sorgente", "Tipo sorgente"))
    source.set_value(next(o for o in source.options if "Obsidian" in o)).run()
    next(t for t in at.sidebar.text_input if t.label.startswith("Percorso")).set_value(str(folder)).run()
    size = next(s for s in at.sidebar.slider if s.label == "Dimensione chunk (caratteri)")
    size.set_value(800).run()
    side = _sidebar_text(at)
    assert "verrà rifatto, perché è cambiato: la dimensione dei chunk (era 400, ora 800)" in side
    assert "verrà aggiornato" not in side
    _button(at, "🔄 Indicizza Vault Obsidian").click().run()
    assert not at.exception, at.exception
    assert "Indicizzazione completata: 4 documenti" in _sidebar_text(at)
    assert _info()["chunk_size"] == 800 and _info()["exclusions"][-1] == "_demo"


# ============================================================================
# Dopo le prove a mano: la riga dei PDF dice subito l'elenco di adesso, e il
# riquadro «Indicizza una sorgente nuova» non cambia posto
# ============================================================================

def test_nell_app_tolto_l_ultimo_pdf_la_riga_sparisce_al_primo_aggiorna(monkeypatch, tmp_path):
    folder = tmp_path / "Cartella_Prova"
    _note(folder, "nota.md")
    pdf_rovinato(folder / "verbale_rovinato.pdf")
    _index(folder, extensions=WITH_PDF)
    _restart()
    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    assert [e.label for e in _pdf_box(at)] == ["⚠️ 1 PDF non letto"]

    (folder / "verbale_rovinato.pdf").unlink()
    next(b for b in at.sidebar.button if b.key == "kb_index_update").click().run()
    assert not at.exception, at.exception
    # niente da scrivere fra i chunk, ma l'elenco dei PDF si è svuotato: la riga
    # non c'è più già in questo giro, e l'esito si vede lo stesso
    assert _pdf_box(at) == []
    assert any("Niente da aggiornare: 1 file invariato" in s.value for s in at.sidebar.success)
    assert not any(k in _info() for k in index_info.PDF_FIELDS)

def test_nell_app_un_aggiorna_fermato_da_un_errore_lo_dice_con_le_righe_di_adesso(monkeypatch, tmp_path):
    folder = tmp_path / "Cartella_Prova"
    _note(folder, "nota.md")
    _index(folder)
    _restart()
    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)
    assert "rimasto a metà" not in _sidebar_text(at)

    def broken(*args, **kwargs):
        raise RuntimeError("disco pieno")

    monkeypatch.setattr("rag.incremental.apply_plan", broken)
    _note(folder, "nuova.md")
    next(b for b in at.sidebar.button if b.key == "kb_index_update").click().run()
    assert not at.exception, at.exception
    # l'errore si legge, e sotto le statistiche c'è già la riga dell'aggiornamento a metà
    assert any("interrotto da un errore (disco pieno)" in e.value for e in at.sidebar.error)
    assert "L'ultimo aggiornamento è rimasto a metà" in _sidebar_text(at)


def _place_of(block, label, path=()):
    """Dove sta, nell'albero della pagina, il riquadro con questa etichetta: gli indici dalla radice."""
    for position, child in block.children.items():
        if getattr(child, "label", None) == label and getattr(child, "type", "") == "expander":
            return path + (position,)
        if getattr(child, "children", None):
            found = _place_of(child, label, path + (position,))
            if found:
                return found
    return None


def test_nell_app_il_riquadro_della_sorgente_nuova_non_cambia_posto(monkeypatch, tmp_path):
    """
    Streamlit riconosce un riquadro dal posto che occupa: se il posto cambia lo
    ridisegna chiuso, anche se era stato aperto a mano. Sopra il riquadro gli
    elementi vanno e vengono; il suo posto deve restare quello, e cambiare solo
    dopo un lavoro riuscito (è così che si richiude).
    """
    from ui.sidebar.knowledge_base import KB_NEW_SOURCE_TURN_KEY, NEW_SOURCE_LABEL

    folder = tmp_path / "Cartella_Prova"
    _note(folder, "nota.md")
    pdf_rovinato(folder / "verbale_rovinato.pdf")
    _index(folder, extensions=WITH_PDF)
    other = tmp_path / "Altra"
    _note(other, "nota.md")
    _index(other)
    _restart()
    monkeypatch.setattr("ui.sidebar.knowledge_base.load_wiki_config", lambda: None)
    at, _ = _app(monkeypatch, tmp_path, use_knowledge_base=True)

    def place():
        assert not at.exception, at.exception
        found = _place_of(at.sidebar, NEW_SOURCE_LABEL)
        assert found, "il riquadro non c'è"
        return found

    def press(key):
        next(b for b in at.sidebar.button if b.key == key).click().run()

    start = place()
    assert KB_NEW_SOURCE_TURN_KEY not in at.session_state

    # sopra compare e sparisce la conferma di «Rifai»
    press("kb_index_rebuild")
    assert any("Rifaccio l'indice" in w.value for w in at.sidebar.warning)
    assert place() == start
    press("kb_index_rebuild_no")
    assert place() == start

    # si sceglie l'altro indice: sopra cambiano le righe (uno ha la riga dei PDF, l'altro no)
    menu = next(s for s in at.sidebar.selectbox if s.label == "Indice in uso")
    with_pdf = len(_pdf_box(at))
    names = [e["name"] for e in at.session_state["kb_manager"].list_indexes()]
    menu.set_value(next(n for n in names if n != menu.value)).run()
    assert len(_pdf_box(at)) != with_pdf
    assert place() == start

    # si cambia tipo di sorgente, si scrive il percorso, si spunta una casella, si muove un cursore
    source = next(s for s in at.sidebar.selectbox if s.label == "Tipo sorgente")
    source.set_value(next(o for o in source.options if "Obsidian" in o)).run()
    assert place() == start
    source = next(s for s in at.sidebar.selectbox if s.label == "Tipo sorgente")
    source.set_value(next(o for o in source.options if "Cartella Locale" in o)).run()
    assert place() == start
    next(t for t in at.sidebar.text_input if t.label == "Percorso cartella").set_value(str(tmp_path)).run()
    assert place() == start
    next(c for c in at.sidebar.checkbox if c.label == ".pdf").set_value(True).run()
    assert place() == start
    next(s for s in at.sidebar.slider if s.label == "Dimensione chunk (caratteri)").set_value(800).run()
    assert place() == start
    assert KB_NEW_SOURCE_TURN_KEY not in at.session_state

    # un aggiornamento riuscito lo richiude: passa all'altro posto, e ci resta
    # quando l'esito, al giro dopo, sparisce da sopra. (L'indice senza PDF:
    # «Niente da aggiornare» si scrive sul posto, e quello che è scritto nel
    # riquadro resta com'è.)
    menu = next(s for s in at.sidebar.selectbox if s.label == "Indice in uso")
    menu.set_value(next(e["name"] for e in at.session_state["kb_manager"].list_indexes()
                        if index_info.entry_name(e) == "Altra")).run()
    assert place() == start
    press("kb_index_update")
    assert any("Niente da aggiornare" in s.value for s in at.sidebar.success)
    after = place()
    assert after != start and at.session_state[KB_NEW_SOURCE_TURN_KEY] == 1
    at.run()
    assert not any("Niente da aggiornare" in s.value for s in at.sidebar.success)
    assert place() == after
    assert next(t for t in at.sidebar.text_input if t.label == "Percorso cartella").value == str(tmp_path)

    # e un'indicizzazione riuscita dal riquadro lo riporta al primo
    new = tmp_path / "Nuova"
    _note(new, "nota.md")
    next(t for t in at.sidebar.text_input if t.label == "Percorso cartella").set_value(str(new)).run()
    assert place() == after
    _button(at, "🔄 Indicizza Documenti").click().run()
    assert "Indicizzazione completata" in _sidebar_text(at)
    assert place() == start and at.session_state[KB_NEW_SOURCE_TURN_KEY] == 2
