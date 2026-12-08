# ui/sidebar/knowledge_base.py
# DeepAiUG v1.19.1 - Sidebar: il pannello della Knowledge Base
# ============================================================================
# 🆕 v1.19.1: i PDF senza testo e quelli non letti si vedono (nell'esito e sotto
#    le statistiche); il pulsante di «Indicizza una sorgente nuova», su una
#    cartella che ha già un indice con gli stessi parametri, lo aggiorna.
# 🆕 v1.19.0: «📂 Cartelle escluse» nell'indice in uso e in «Indicizza una
#    sorgente nuova»; «🧹 Libera spazio» guarda anche la KB Chat.
# 🆕 v1.18.0: «🔄 Aggiorna» ricalcola solo i file cambiati dell'indice scelto
#    (cartelle e vault), e un'indicizzazione interrotta si può riprendere
#    («▶️ Riprendi») o buttare via. Niente parte da solo.
# 🆕 v1.17.0: più indici insieme. Il pannello ha un menu «Indice in uso» con
#    gli indici già fatti (vault, cartelle, wiki) e, sotto, un riquadro
#    richiudibile «➕ Indicizza una sorgente nuova» con tutto quello che c'era.
# 🆕 v1.12.0: container parameter per supporto st.expander
# ============================================================================

import hashlib
import json
from pathlib import Path
from datetime import datetime
import streamlit as st

from config import (
    DEFAULT_CHUNK_SIZE,
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_TOP_K_RESULTS,
    CHUNK_SIZE_MIN,
    CHUNK_SIZE_MAX,
    CHUNK_OVERLAP_MAX,
    TOP_K_MAX,
    WIKI_TYPES,
    VAULT_TYPES,
)
from config.settings import (
    load_wiki_config,
    get_available_sources,
    get_source_adapter_config,
    is_source_type_available,
    get_missing_package,
)
from rag import (
    KnowledgeBaseManager,
    TextChunker,
    LocalFolderAdapter,
    MediaWikiAdapter,
    DokuWikiAdapter,
)
from config.constants import VAULT_SESSION_KEY, VAULT_LAST_SYNC_KEY, VAULT_FILE_COUNT_KEY
from core.url_validator import is_blocked, classify_url
from core.egress import classify_destination, outside_label  # v1.16.0 P2
from rag.vault import (
    detect_vault_type,
    default_exclusions,
    exclusions_text,
    list_files,
    parse_exclusions,
)
from rag.embeddings import (
    get_seconds_per_wiki_page,
    format_eta,
    format_remaining,
    get_active_model_tag,
    get_default_seconds_per_chunk,
)
from rag import index_info, chroma_folders
from core.kb_chat_indexer import chat_kb_orphan_folders, remove_chat_kb_orphan_folders
import time

# v1.16.3 — chiavi di sessione: l'avviso lasciato dall'apertura di una
# conversazione (ui/sidebar/conversations.py) e l'esito dell'ultima
# indicizzazione, mostrato al giro dopo
KB_CONVERSATION_NOTICE_KEY = "kb_conversation_notice"
KB_INDEX_DONE_KEY = "kb_index_done"
# v1.19.1 — l'avviso dei PDF senza testo o non letti, sotto l'esito
KB_INDEX_WARN_KEY = "kb_index_warn"
# v1.19.1 — un lavoro finito con un errore: si dice al giro dopo, in cima, così
# le statistiche e le righe sotto sono quelle dell'indice com'è rimasto
KB_INDEX_FAIL_KEY = "kb_index_fail"
# v1.19.1 — quante volte «Indicizza una sorgente nuova» è stato richiuso da un
# lavoro riuscito (vedi _close_new_source)
KB_NEW_SOURCE_TURN_KEY = "kb_new_source_turn"
# v1.17.0 — il menu «Indice in uso», l'azione in attesa di conferma (rifare o
# cancellare), e la sorgente da proporre in «Indicizza una sorgente nuova»
# quando si apre una conversazione salvata
KB_INDEX_SELECT_KEY = "kb_index_select"
KB_INDEX_SYNCED_KEY = "kb_index_synced"
KB_INDEX_PENDING_KEY = "kb_index_pending"
KB_CLEANUP_PENDING_KEY = "kb_cleanup_pending"  # v1.18.1 — la conferma di «Libera spazio»
KB_SOURCE_PRESELECT_KEY = "kb_source_preselect"
# v1.19.0 — la riga lasciata da «Salva» del campo «Cartelle escluse»: resta
# sotto l'indice finché non si preme «Aggiorna» (o «Rifai»)
KB_EXCLUSIONS_NOTE_KEY = "kb_exclusions_note"
EXCLUSIONS_LABEL = "Cartelle escluse"
EXCLUSIONS_HELP = (
    "Una cartella per riga: il nome («_demo», «Excalidraw») o un pezzo di percorso a "
    "partire dalla sorgente («logseq/bak»). Un nome solo toglie tutte le cartelle che si "
    "chiamano così, a qualunque livello. Niente percorsi assoluti, niente «..», niente "
    "caratteri jolly. Le cartelle e i file che cominciano con il punto (.obsidian, "
    ".trash, .claude) restano fuori sempre, senza scriverli qui."
)
NEW_SOURCE_LABEL = "➕ Indicizza una sorgente nuova"
# v1.18.0 — quanto si aspetta che il lavoro interrotto da un clic finisca il
# blocco in corso (un blocco da 32 chunk prende 3–8 secondi sulla CPU)
WAIT_FOR_STOP_SECONDS = 30

CHUNK_SIZE_STEP = 100
CHUNK_OVERLAP_STEP = 50


def clamp_to_slider(value, low: int, high: int, step: int = 1, default: int = None) -> int:
    """
    v1.16.3 — Un valore salvato fuori dall'intervallo del cursore (una
    conversazione o un indice fatti con chunk da 2000) non deve dare errore:
    il cursore si ferma al limite.
    """
    try:
        number = int(value)
    except (TypeError, ValueError):
        number = low if default is None else int(default)
    number = low + round((number - low) / step) * step
    return max(low, min(high, number))


def restore_vault_state(info: dict) -> bool:
    """
    v1.16.3 — Lo stato del vault nella sessione (etichetta, ultima
    sincronizzazione, numero di file) ricostruito dai dati registrati con
    l'indice: dopo un riavvio, o aprendo una conversazione salvata, senza
    reindicizzare. False se l'indice non è di una cartella locale registrata.
    """
    if not index_info.is_recorded(info) or info.get("source_type", "local") != "local":
        return False
    folder = str(info["source"])
    kind = info.get("kind")
    if kind in VAULT_TYPES:
        vault_info = {**VAULT_TYPES[kind], "type": kind}  # v1.17.0: registrato con l'indice
    elif Path(folder).is_dir():
        vault_info = detect_vault_type(folder)
    else:
        vault_info = {**VAULT_TYPES["folder"], "type": "folder"}
    when = index_info.indexed_at(info)
    st.session_state[VAULT_SESSION_KEY] = vault_info
    st.session_state[VAULT_LAST_SYNC_KEY] = when.timestamp() if when else time.time()
    st.session_state[VAULT_FILE_COUNT_KEY] = int(info.get("documents", 0) or 0)
    return True


def sync_vault_state(entry) -> None:
    """
    v1.17.0 — Lo stato del vault nella sessione dice sempre l'indice in uso:
    se è di una cartella o di un vault si ricostruisce dai suoi dati, se è di
    una wiki (o non c'è nessun indice) si toglie.
    """
    if entry and restore_vault_state(entry.get("info") or {}):
        return
    for key in (VAULT_SESSION_KEY, VAULT_LAST_SYNC_KEY, VAULT_FILE_COUNT_KEY):
        st.session_state.pop(key, None)


def conversation_kb_fields() -> dict:
    """
    v1.17.0 — Che cosa si salva con una conversazione: la raccolta dell'indice
    in uso e, se è di una cartella o di un vault, il suo percorso. Fino alla
    1.16.3 si salvava il percorso scritto nel campo, che ora può non essere
    quello dell'indice scelto dal menu.
    """
    fields = {"kb_folder_path": st.session_state.get("kb_folder_path", ""), "kb_index": ""}
    if not st.session_state.get("use_knowledge_base"):
        return fields
    kb_manager = st.session_state.get("kb_manager")
    entry = kb_manager.active_index() if kb_manager else None
    if entry:
        info = entry.get("info") or {}
        fields["kb_index"] = entry["name"]
        if index_info.is_recorded(info):
            local = info.get("source_type", "local") == "local"
            fields["kb_folder_path"] = str(info["source"]) if local else ""
    return fields


def preselect_source_for_folder(folder_path: str, entry=None) -> None:
    """
    v1.17.0 — Aprendo una conversazione salvata: «Indicizza una sorgente
    nuova» propone la sua cartella, con il tipo giusto e il percorso già
    scritto. (Fino alla 1.16.3 il campo del percorso del vault restava vuoto:
    la sua chiave è per tipo di vault e nessuno la riempiva.)
    """
    kind = ((entry or {}).get("info") or {}).get("kind")
    if kind not in VAULT_TYPES:
        kind = detect_vault_type(folder_path).get("type", "folder") if Path(folder_path).is_dir() else "folder"
    if kind != "folder":
        st.session_state[f"kb_vault_path_{kind}"] = folder_path
        st.session_state.pop(f"input_kb_vault_path_{kind}", None)
        st.session_state[KB_SOURCE_PRESELECT_KEY] = {"category": "vault", "id": kind}
    else:
        st.session_state[KB_SOURCE_PRESELECT_KEY] = {"category": "local", "path": folder_path}


def _preselect_index(options: list, routing: dict) -> int:
    """La voce del menu delle sorgenti da proporre (vedi preselect_source_for_folder)."""
    wanted = st.session_state.get(KB_SOURCE_PRESELECT_KEY) or {}
    for i, label in enumerate(options):
        category, value = routing.get(label, (None, None))
        if wanted.get("category") == "vault" and category == "vault" and value == wanted.get("id"):
            return i
        if wanted.get("category") == "local":
            if category == "wiki" and value == "local":
                return i
            if category == "yaml" and isinstance(value, dict) and value.get("type") == "local":
                return i
    return 0


# Container di modulo — settato da render_knowledge_base_config()
_container = None


def _close_new_source() -> None:
    """
    v1.19.1 — Dopo un'indicizzazione o un aggiornamento riusciti il riquadro
    «Indicizza una sorgente nuova» si richiude. Streamlit 1.53 non lascia
    chiudere un riquadro dal codice: al giro dopo lo si disegna nell'altro dei
    suoi due posti, e un riquadro in un posto nuovo nasce chiuso.
    """
    st.session_state[KB_NEW_SOURCE_TURN_KEY] = st.session_state.get(KB_NEW_SOURCE_TURN_KEY, 0) + 1


# ----------------------------------------------------------------------------
# v1.19.0 — il campo «Cartelle escluse»
# ----------------------------------------------------------------------------

def _exclusions_key(prefix: str, source: str, patterns: list) -> str:
    """
    La chiave del campo: cambia con la sorgente e con l'elenco di partenza,
    così quando si scrive un altro percorso, o si salvano le esclusioni
    dell'indice, il campo riparte dall'elenco giusto e non da quello di prima.
    """
    raw = json.dumps([str(source), [str(p) for p in patterns]], ensure_ascii=False)
    return f"kb_excl_{prefix}_{hashlib.sha1(raw.encode('utf-8')).hexdigest()[:10]}"


def _exclusions_input(target, prefix: str, source: str, initial: list):
    """
    Il campo, una cartella per riga. Restituisce (elenco, errori): se ci sono
    errori li mostra sotto il campo e l'elenco non va usato.
    """
    text = target.text_area(
        EXCLUSIONS_LABEL,
        value=exclusions_text(initial),
        key=_exclusions_key(prefix, source, initial),
        height=150,
        help=EXCLUSIONS_HELP,
    )
    patterns, errors = parse_exclusions(text)
    if errors:
        target.error("❌ Cartelle escluse da correggere: " + "; ".join(errors) + ".")
    return patterns, errors


def _new_source_exclusions(prefix: str, folder_path: str, vault_type: str = None):
    """
    In «Indicizza una sorgente nuova», per cartelle e vault: il campo, già
    riempito. Se la cartella ha già un indice, con le esclusioni registrate
    con quell'indice (indicizzarla da qui non le riporta a quelle di serie);
    se no, con quelle di serie del tipo di vault riconosciuto.
    Restituisce (elenco da usare per contare, elenco valido o None).
    """
    kb_manager: KnowledgeBaseManager = st.session_state.get("kb_manager")
    existing = kb_manager.find_folder_index(folder_path) if kb_manager else None
    if existing is not None:
        initial = kb_manager.exclusions_of(existing)
        origin = f"Sono quelle registrate con l'indice di «{index_info.entry_name(existing)}»."
    else:
        initial = default_exclusions(folder_path, vault_type)
        origin = "Sono quelle di serie per questo tipo di sorgente: puoi toglierne o aggiungerne."
    patterns, errors = _exclusions_input(_container, f"new_{prefix}", folder_path, initial)
    _container.caption(
        f"{origin} Le cartelle e i file che cominciano con il punto restano fuori sempre."
    )
    return (initial, None) if errors else (patterns, patterns)


def _render_index_exclusions(kb_manager, entry: dict):
    """
    Sotto le azioni dell'indice scelto, poco in vista: «Cartelle escluse»,
    l'elenco registrato con l'indice, modificabile, con «Salva». Dopo il
    salvataggio una riga dice quanti file usciranno e quanti entreranno al
    prossimo «Aggiorna»; non parte niente da solo.
    """
    info = entry.get("info") or {}
    if not index_info.is_recorded(info) or info.get("source_type", "local") != "local":
        return
    name = entry["name"]
    note = st.session_state.get(KB_EXCLUSIONS_NOTE_KEY) or {}
    if note.get("name") == name:
        _container.info(note["text"])
    registered = kb_manager.exclusions_of(entry)
    source = str(info["source"])
    # Il riquadro resta aperto finché nel campo c'è qualcosa di non salvato:
    # altrimenti al primo giro della pagina si richiude e nasconde gli errori
    # (visto nell'app: scrivendo nel campo il riquadro si chiudeva).
    typed = st.session_state.get(_exclusions_key(f"idx_{name}", source, registered))
    dirty = typed is not None and typed != exclusions_text(registered)
    with _container.expander(f"📂 {EXCLUSIONS_LABEL}", expanded=dirty):
        patterns, errors = _exclusions_input(st, f"idx_{name}", source, registered)
        st.caption(
            "È l'elenco registrato con questo indice. Le cartelle e i file che cominciano "
            "con il punto restano fuori sempre. Dopo «Salva» non parte niente: i file "
            "escono ed entrano al prossimo «🔄 Aggiorna», senza rifare l'indice."
        )
        save = st.button("💾 Salva", key=f"kb_excl_save_{name}", use_container_width=True)
        if save and errors:
            st.warning("Non ho salvato niente: prima correggi le righe segnate qui sopra.")
    if not save or errors:
        return
    result = kb_manager.set_exclusions(name, patterns)
    if result["status"] == "saved":
        st.session_state[KB_EXCLUSIONS_NOTE_KEY] = {"name": name, "text": result["message"]}
        st.rerun()
    # «niente da salvare», un'altra scheda al lavoro, un errore: fuori dal riquadro, che è chiuso
    (_container.error if result["status"] == "error" else _container.info)(result["message"])


def render_knowledge_base_config(connection_type: str, base_url: str = "", container=None):
    """
    Renderizza la sezione Knowledge Base nella sidebar.
    Supporta: Cartella Locale, MediaWiki, DokuWiki.

    Args:
        connection_type: Tipo connessione corrente (per privacy check)
        base_url: URL del server modelli attivo (per il banner privacy H3b)
        container: Container Streamlit in cui renderizzare (default: st.sidebar)
    """
    global _container
    _container = container or st.sidebar

    _container.markdown("### 📚 Knowledge Base")

    # Toggle principale
    use_kb = _container.checkbox(
        "🔍 Usa Knowledge Base",
        value=st.session_state.get("use_knowledge_base", False),
        help="Cerca nei documenti prima di rispondere"
    )
    st.session_state["use_knowledge_base"] = use_kb

    if not use_kb:
        _container.caption(
            "Disponibili: 📁 Cartella locale · 🌐 MediaWiki · 📖 DokuWiki · "
            "🧠 Obsidian Vault · …  Attiva per configurare."
        )
        return

    # Avviso privacy — 🔒 v1.16.0 P2: la destinazione reale (core.egress).
    # Fuori casa la KB non si usa: la sidebar LLM torna a Ollama locale.
    destination = st.session_state.get("egress_destination") or classify_destination(
        connection_type, None, base_url
    )
    if destination["outside"]:
        if destination["category"] == "link_local":
            _container.error("🔒 Connessione bloccata - endpoint metadati cloud")
        else:
            _container.error(f"🔒 {outside_label(destination)}: KB bloccata per privacy!")
    else:
        _container.success("🔒 Privacy reale - dati e chat restano nella tua rete")

    panel = _container
    kb_manager: KnowledgeBaseManager = st.session_state.get("kb_manager")
    notice = st.session_state.get(KB_CONVERSATION_NOTICE_KEY)

    # v1.19.1 — tutto quello che sta sopra «Indicizza una sorgente nuova» va in
    # un contenitore solo. Lì dentro gli elementi vanno e vengono (un esito, la
    # riga dei PDF, una conferma), e Streamlit riconosce un riquadro dal posto
    # che occupa: quando il posto cambiava lo prendeva per uno nuovo e lo
    # ridisegnava chiuso, mentre si scriveva il percorso (dalla 1.17.0).
    # Così il riquadro è sempre allo stesso posto, e aperto a mano resta aperto.
    _container = panel.container()
    try:
        # v1.16.3 — l'esito dell'ultima indicizzazione, e l'avviso lasciato
        # dall'apertura di una conversazione la cui cartella non ha un indice
        done = st.session_state.pop(KB_INDEX_DONE_KEY, None)
        if done:
            _container.success(done)
        fail = st.session_state.pop(KB_INDEX_FAIL_KEY, None)
        if fail:
            _container.error(fail)
        warn = st.session_state.pop(KB_INDEX_WARN_KEY, None)
        if warn:
            _container.warning(warn)
        if notice:
            _container.warning(notice)

        # ========== b) c) L'INDICE IN USO ==========
        # v1.17.0 — gli indici già fatti, in un menu: si sceglie e si interroga
        # subito, senza riscrivere il percorso
        entry = kb_manager.active_index() if kb_manager else None
        entries = kb_manager.list_indexes() if kb_manager else []
        changed = getattr(kb_manager.vector_store, "index_changed", None) if kb_manager else None
        if changed:
            # un'altra scheda del browser ha rifatto o cancellato l'indice in uso
            kb_manager.vector_store.index_changed = None
            _container.info(changed)
        # v1.18.0 — un'indicizzazione rimasta a metà: «Riprendi» o «Butta via»
        if kb_manager:
            _render_interrupted(kb_manager, entries)
        entry = _render_index_menu(kb_manager, entries, entry)
        # v1.18.1 — le cartelle di indici vecchi rimaste sul disco
        if kb_manager:
            _render_old_folders(kb_manager)
    finally:
        _container = panel

    # ========== d) UNA SORGENTE NUOVA ==========
    # Chiuso se c'è almeno un indice, aperto se non ce n'è nessuno (o se una
    # conversazione appena aperta chiede una cartella che non ha un indice).
    # Due posti, uno occupato dal riquadro e l'altro da un segnaposto vuoto: si
    # scambiano per richiuderlo dopo un lavoro riuscito (vedi _close_new_source).
    places = panel.container()
    second = st.session_state.get(KB_NEW_SOURCE_TURN_KEY, 0) % 2 == 1
    if second:
        places.empty()
    _container = places.expander(NEW_SOURCE_LABEL, expanded=not entries or bool(notice))
    try:
        _render_new_source()
    finally:
        _container = panel
    if not second:
        places.empty()

    if entries:
        _render_rag_params()
    # lo stato del vault dice l'indice in uso, non il percorso scritto qui sopra
    sync_vault_state(entry)


def _render_new_source():
    """Il riquadro «Indicizza una sorgente nuova»: tipo, percorso, chunk, pulsante."""
    # Carica config sorgenti
    sources_config = load_wiki_config()

    # Determina modalità
    if sources_config:
        mode = sources_config.get("mode", "selectable")
        available_sources = get_available_sources(sources_config)
    else:
        mode = "custom"
        available_sources = []

    if mode == "fixed" and available_sources:
        # Modalità fissa: usa la sorgente predefinita
        default_id = sources_config.get("default_source", sources_config.get("default_wiki"))
        source = next((s for s in available_sources if s["id"] == default_id), available_sources[0])
        _container.info(f"{source.get('icon', '📄')} **{source['name']}** (fisso)")
        _render_source_config(source, sources_config)

    elif mode == "selectable" and available_sources:
        # Modalità selezionabile: mostra dropdown con tutte le sorgenti
        _render_source_selector(available_sources, sources_config)

    else:
        # Modalità custom: permette scelta libera del tipo
        _render_custom_source_selector()


def _render_index_menu(kb_manager, entries: list, active_entry):
    """
    v1.17.0 — Il menu «Indice in uso» e, sotto, le statistiche e le due azioni
    dell'indice scelto. Restituisce la voce in uso (None se non ci sono indici).
    """
    if not entries:
        _container.info("💡 Nessun indice ancora: indicizza una sorgente qui sotto per iniziare.")
        return None

    by_name = {e["name"]: e for e in entries}
    names = list(by_name)
    active = active_entry["name"] if active_entry and active_entry["name"] in by_name else names[0]

    # Il menu segue l'indice in uso quando cambia da fuori (un'indicizzazione
    # finita, una conversazione aperta, un indice cancellato)
    if (st.session_state.get(KB_INDEX_SYNCED_KEY) != active
            or st.session_state.get(KB_INDEX_SELECT_KEY) not in by_name):
        st.session_state[KB_INDEX_SELECT_KEY] = active
        st.session_state[KB_INDEX_SYNCED_KEY] = active

    selected = _container.selectbox(
        "Indice in uso",
        names,
        format_func=lambda name: index_info.entry_label(by_name[name]),
        key=KB_INDEX_SELECT_KEY,
        help="Gli indici già fatti: vault, cartelle e wiki. Scegline uno e fai "
             "subito le domande: non serve riscrivere il percorso né la password. "
             "Le risposte cercano solo nell'indice scelto.",
    )
    if selected != active:
        kb_manager.use_index(selected)
        st.session_state[KB_INDEX_SYNCED_KEY] = selected
        st.session_state.pop(KB_CONVERSATION_NOTICE_KEY, None)
        st.session_state.pop(KB_INDEX_PENDING_KEY, None)

    entry = by_name[selected]
    sync_vault_state(entry)
    _render_kb_stats(entry)
    _render_index_actions(kb_manager, entry)
    _render_index_exclusions(kb_manager, entry)
    return entry


def _rebuild_config(entry: dict):
    """
    v1.17.0 — Con che cosa si rifà un indice: (tipo, configurazione, None),
    oppure (None, None, perché non si può da qui).

    Cartelle e vault: percorso, estensioni ed esclusioni registrati con
    l'indice, se la cartella c'è ancora. Wiki di wiki_sources.yaml: la
    configurazione del file. Wiki configurata a mano: no, le credenziali non
    si conservano con l'indice.
    """
    info = entry.get("info") or {}
    if not index_info.is_recorded(info):
        return None, None, (
            "ℹ️ Di questo indice non è registrata la sorgente (è stato fatto prima "
            f"della 1.16.3): per rifarlo indicizza la sua cartella da «{NEW_SOURCE_LABEL}», "
            "poi questo si può cancellare."
        )
    source_type = info.get("source_type", "local")
    source = str(info["source"])

    if source_type == "local":
        if not Path(source).is_dir():
            return None, None, (
                f"⚠️ La cartella `{source}` non c'è più (spostata, rinominata o su un "
                "disco non collegato). L'indice si può ancora interrogare, ma non rifare da qui."
            )
        vault_info = detect_vault_type(source)
        return "local", {
            "folder_path": source,
            # un indice fatto con la 1.16.3 non ha estensioni ed esclusioni
            # registrate: valgono quelle del tipo di vault riconosciuto
            "extensions": info.get("extensions") or vault_info["include_ext"],
            "recursive": bool(info.get("recursive", True)),
            # v1.19.0 — l'elenco registrato vale così com'è, anche vuoto
            "exclude_patterns": (
                list(info["exclusions"]) if info.get("exclusions") is not None
                else default_exclusions(source)
            ),
        }, None

    sources_config = load_wiki_config() or {}
    source_id = info.get("source_id")
    sources = sources_config.get("sources", sources_config.get("wikis", {})) or {}
    if source_id and source_id in sources:
        if not is_source_type_available(source_type):
            return None, None, f"❌ Pacchetto `{get_missing_package(source_type)}` non installato"
        config = get_source_adapter_config(
            source_id, sources_config, sources_config.get("global_settings", {})
        )
        config["source_id"] = source_id
        config["display_name"] = sources[source_id].get("name", source_id)
        return source_type, config, None
    return None, None, (
        f"ℹ️ Questa wiki è stata configurata a mano: per rifarne l'indice ripassa da "
        f"«{NEW_SOURCE_LABEL}». Le credenziali non si conservano con l'indice, ed è giusto così."
    )


def _render_interrupted(kb_manager, entries: list):
    """
    v1.18.0 — Le indicizzazioni rimaste a metà (l'app chiusa, un errore, un
    clic altrove mentre lavorava). Quello che era già scritto è salvato in una
    raccolta provvisoria: «Riprendi» riparte dai file che mancano, «Butta via»
    la toglie. Non riprende mai da sola.
    """
    for item in kb_manager.list_interrupted():
        info = item.get("info") or {}
        shown = index_info.source_name(info)
        if item.get("working") and item.get("mine"):
            # È il lavoro di prima di questa stessa scheda: hai premuto altro
            # mentre indicizzava. Streamlit ha già fatto ripartire la pagina,
            # ma quel lavoro si ferma solo alla fine del blocco in corso
            # (qualche secondo): lo si aspetta, poi si propone «Riprendi».
            slot = _container.empty()
            slot.info(f"⏳ Fermo l'indicizzazione di «{shown}»: finisce il blocco in corso…")
            stopped = kb_manager.vector_store.wait_until_idle(item["name"], WAIT_FOR_STOP_SECONDS)
            slot.empty()
            if not stopped:
                _container.info(
                    f"⏳ L'indicizzazione di «{shown}» si sta ancora fermando: fra qualche "
                    f"secondo, al prossimo clic, qui trovi «▶️ Riprendi»."
                )
                continue
            item = next(
                (i for i in kb_manager.list_interrupted() if i["name"] == item["name"]), None
            )
            if item is None:
                continue
            info = item.get("info") or {}
        text = index_info.interrupted_text(item)
        if item.get("working"):
            _container.info("⏳ " + text.replace(" interrotta", " in corso in un'altra scheda") + ".")
            continue
        has_index = any(e["name"] == item["final"] for e in entries)
        saved = int(item.get("chunk_count") or 0)
        _container.warning(
            f"⏸️ {text}. Quello che era già scritto è salvato"
            + (f" ({index_info.thousands(saved)} chunk)" if saved else "")
            + (": l'indice di prima resta in uso finché non finisce." if has_index else ".")
        )
        if _container.button(
            "▶️ Riprendi", key=f"kb_resume_{item['name']}", use_container_width=True, type="primary",
            help=f"Riparte dai file di «{shown}» che mancano, con i parametri di quando è "
                 f"cominciata (chunk {index_info.format_params(info) or 'registrati'}). I file già "
                 f"scritti si controllano: quelli cambiati nel frattempo si rifanno.",
        ):
            _resume(kb_manager, item)
        if _container.button(
            "🗑️ Butta via", key=f"kb_discard_{item['name']}", use_container_width=True,
            help=f"Toglie il lavoro a metà di «{shown}», e solo quello: gli indici già fatti restano.",
        ):
            if kb_manager.discard_interrupted(item["name"]):
                st.session_state[KB_INDEX_DONE_KEY] = f"🗑️ Indicizzazione a metà di «{shown}» buttata via."
            st.rerun()


def _resume(kb_manager, item: dict):
    """«Riprendi»: la barra, la stima sui chunk che mancano, l'esito."""
    plan_slot = _container.empty()
    progress_bar = _container.progress(0, text="🔎 Controllo che cosa è già scritto…")

    def _ui_progress(status: str, frac: float):
        progress_bar.progress(min(frac, 1.0), text=status)

    def _ui_plan(n_documents: int, n_chunks: int, eta_seconds: float):
        _show_local_plan(plan_slot, n_documents, n_chunks, eta_seconds, resumed=True)

    started = time.monotonic()
    result = kb_manager.resume_index(item["name"], progress_callback=_ui_progress, plan_callback=_ui_plan)
    if result["status"] == "done":
        stats = kb_manager.get_stats()
        st.session_state[KB_INDEX_DONE_KEY] = (
            f"✅ Indicizzazione ripresa e completata: "
            f"{index_info.counts_text(stats.get('document_count', 0), stats.get('chunk_count', 0))}; "
            f"la ripresa ha preso {index_info.format_seconds(time.monotonic() - started)}"
        )
        st.session_state[KB_INDEX_WARN_KEY] = index_info.pdf_notice(stats.get("index"))
        st.session_state.pop(KB_CONVERSATION_NOTICE_KEY, None)
        _close_new_source()
        st.rerun()
    progress_bar.empty()
    plan_slot.empty()
    if result["status"] == "error":
        # v1.19.1 — si riparte: quello che c'è sopra è già disegnato, e dice i numeri di prima
        st.session_state[KB_INDEX_FAIL_KEY] = result["message"]
        st.rerun()
    _container.warning(result["message"])


def _update(kb_manager, entry: dict, confirm_missing: bool = False):
    """
    v1.18.0 — «Aggiorna»: dice che cosa ha trovato, mostra la barra con il
    tempo che manca, e alla fine il riepilogo. Non chiede conferma, perché non
    butta via niente; la chiede solo se più della metà dei file risulta
    sparita. Se l'aggiornamento a pezzi non vale, propone «Rifai».
    """
    name = entry["name"]
    plan_slot = _container.empty()
    progress_bar = _container.progress(0, text="🔎 Confronto la cartella con l'indice…")

    def _ui_progress(status: str, frac: float):
        progress_bar.progress(min(frac, 1.0), text=status)

    def _ui_plan(counts: dict, n_chunks: int, eta_seconds: float):
        work = (
            f"{index_info.thousands(n_chunks)} chunk da ricalcolare, {format_eta(max(1, eta_seconds))}"
            if n_chunks else "nessun chunk da ricalcolare"
        )
        plan_slot.info(f"🔎 Trovati: {index_info.found_text(counts)}  \n⏱️ {work}")

    result = kb_manager.update_index(
        name, progress_callback=_ui_progress, plan_callback=_ui_plan, confirm_missing=confirm_missing
    )
    status = result["status"]
    st.session_state.pop(KB_INDEX_PENDING_KEY, None)
    if status in ("done", "nothing"):
        st.session_state.pop(KB_EXCLUSIONS_NOTE_KEY, None)
    message = result["message"]
    if status == "nothing":
        message += f" (controllo fatto in {index_info.format_seconds(result.get('seconds', 0))})"
    # v1.19.1 — le statistiche e la riga dei PDF, qui sopra, sono già disegnate
    # con i dati di prima del controllo. Se sono cambiati si riparte, e l'esito
    # si legge in cima al giro dopo: anche con «Niente da aggiornare», quando
    # l'elenco dei PDF è appena cambiato (o si è svuotato) o ha un avviso da dare.
    if status == "done" or (status == "nothing" and (result.get("pdf_notice") or result.get("pdf_changed"))):
        st.session_state[KB_INDEX_DONE_KEY] = message
        st.session_state[KB_INDEX_WARN_KEY] = result.get("pdf_notice")
        _close_new_source()
        st.rerun()
    progress_bar.empty()
    plan_slot.empty()
    if status == "nothing":
        # sopra non è cambiato niente: l'esito si scrive qui, senza ripartire
        _close_new_source()
        _container.success(message)
    elif status == "rebuild":
        # non parte: si dice perché e si propone «Rifai», con la stima
        st.session_state[KB_INDEX_PENDING_KEY] = {"action": "rebuild", "name": name, "why": result["message"]}
        st.rerun()
    elif status == "confirm":
        st.session_state[KB_INDEX_PENDING_KEY] = {
            "action": "update_confirm", "name": name, "message": result["message"],
        }
        st.rerun()
    elif status == "error":
        # può essersi fermato a metà: le righe sopra direbbero l'indice di prima
        st.session_state[KB_INDEX_FAIL_KEY] = result["message"]
        st.rerun()
    else:
        _container.warning(result["message"])


def _render_old_folders(kb_manager):
    """
    v1.18.1 — Fino alla 1.18.0 ogni indice rifatto o cancellato lasciava la
    sua cartella sul disco. Se ce ne sono, una riga lo dice («N cartelle di
    indici vecchi, X MB») con «🧹 Libera spazio» e una conferma. Mai da sola;
    se non c'è niente da togliere la riga non compare.

    v1.19.0 — conta e pulisce anche le cartelle lasciate dalla KB Chat
    (knowledge_base/chat_kb_vectorstore): una riga sola e una conferma sola.
    """
    orphans = chroma_folders.merge_results(kb_manager.orphan_folders(), chat_kb_orphan_folders())
    if not orphans.get("count"):
        st.session_state.pop(KB_CLEANUP_PENDING_KEY, None)
        return
    text = index_info.orphans_text(orphans["count"], orphans["bytes"])
    _container.caption(f"🗂️ Sul disco: {text} che nessun indice usa più.")
    blocked = kb_manager.cleanup_blocked()
    if blocked:
        st.session_state.pop(KB_CLEANUP_PENDING_KEY, None)
        _container.caption(f"Per liberare lo spazio aspetta: {blocked}.")
        return
    if _container.button(
        "🧹 Libera spazio", key="kb_cleanup", use_container_width=True,
        help="Cancella dal disco le cartelle degli indici rifatti o cancellati con le versioni "
             "di prima, comprese quelle lasciate dalla KB Chat quando è cambiato il modello "
             "degli embedding. Gli indici che ci sono restano come sono; prima chiede conferma.",
    ):
        st.session_state[KB_CLEANUP_PENDING_KEY] = True
    if not st.session_state.get(KB_CLEANUP_PENDING_KEY):
        return
    _container.warning(
        f"🧹 Cancellare dal disco {text}? Sono resti di indici rifatti o cancellati: "
        f"gli indici che ci sono e i documenti delle sorgenti non si toccano. Non si torna indietro."
    )
    if _container.button("✅ Libera spazio", key="kb_cleanup_yes", use_container_width=True):
        st.session_state.pop(KB_CLEANUP_PENDING_KEY, None)
        result = kb_manager.remove_orphan_folders()
        if not result.get("blocked"):
            # v1.19.0 — anche la KB Chat, nello stesso gesto
            result = {**chroma_folders.merge_results(result, remove_chat_kb_orphan_folders()), "blocked": None}
        st.session_state[KB_INDEX_DONE_KEY] = index_info.cleaned_text(result)
        st.rerun()
    if _container.button("❌ Annulla", key="kb_cleanup_no", use_container_width=True):
        st.session_state.pop(KB_CLEANUP_PENDING_KEY, None)
        st.rerun()


def _render_index_actions(kb_manager, entry: dict):
    """
    Le azioni dell'indice scelto. v1.18.0 — «Aggiorna», la principale, a tutta
    larghezza (solo per cartelle e vault); sotto, poco in vista, «Rifai» (con
    la stima e una conferma) e «Cancella» (con conferma, e solo quello).
    """
    name = entry["name"]
    shown = index_info.entry_name(entry)
    info = entry.get("info") or {}
    updatable = index_info.is_recorded(info) and info.get("source_type", "local") == "local"
    if updatable:
        params = index_info.format_params(info)
        if _container.button(
            "🔄 Aggiorna", key="kb_index_update", use_container_width=True, type="primary",
            help=f"Confronta la cartella di «{shown}» con l'indice e ricalcola solo i file "
                 f"nuovi o cambiati; toglie quelli che non ci sono più. Parte subito, senza "
                 f"conferma: non butta via niente. Usa i parametri registrati con l'indice"
                 + (f" (chunk {params})" if params else "")
                 + ", non i cursori di «Indicizza una sorgente nuova»: per cambiarli c'è «Rifai».",
        ):
            _update(kb_manager, entry)
    col_redo, col_del = _container.columns([2, 3])
    # etichette corte: nella barra laterale due pulsanti affiancati con
    # «…l'indice» vanno a capo lettera per lettera; il resto lo dice l'aiuto
    if col_redo.button(
        "♻️ Rifai", key="kb_index_rebuild", use_container_width=True,
        help=f"Rifai da capo l'indice di «{shown}»: prima vedi la stima del tempo e confermi."
             + ("" if updatable else " Per le wiki «Aggiorna» non c'è: l'indice si rifà per intero."),
    ):
        st.session_state[KB_INDEX_PENDING_KEY] = {"action": "rebuild", "name": name}
    if col_del.button(
        "🗑️ Cancella", key="kb_index_delete", use_container_width=True,
        help=f"Cancella l'indice di «{shown}», e solo quello: prima chiede conferma.",
    ):
        st.session_state[KB_INDEX_PENDING_KEY] = {"action": "delete", "name": name}

    pending = st.session_state.get(KB_INDEX_PENDING_KEY) or {}
    if pending.get("name") != name:
        st.session_state.pop(KB_INDEX_PENDING_KEY, None)
        return
    counts = index_info.counts_text(entry.get("document_count", 0), entry.get("chunk_count", 0))

    if pending["action"] == "update_confirm":
        # v1.18.0 — più della metà dei file dell'indice non si trova più: prima si chiede
        _container.warning(pending.get("message", ""))
        if _container.button("✅ Toglili e aggiorna", key="kb_index_update_yes", use_container_width=True):
            _update(kb_manager, entry, confirm_missing=True)
        if _container.button("❌ Annulla", key="kb_index_update_no", use_container_width=True):
            st.session_state.pop(KB_INDEX_PENDING_KEY, None)
            st.rerun()
        return

    if pending["action"] == "delete":
        _container.warning(
            f"🗑️ Cancellare l'indice di «{shown}» ({counts})? I documenti della sorgente "
            f"non si toccano e gli altri indici restano. Per riaverlo va rifatto."
        )
        # le conferme una sotto l'altra: affiancate, nella barra stretta, vanno a capo
        col_yes = col_no = _container
        if col_yes.button("✅ Cancella", key="kb_index_delete_yes", use_container_width=True):
            st.session_state.pop(KB_INDEX_PENDING_KEY, None)
            if kb_manager.delete_index(name):
                st.session_state[KB_INDEX_DONE_KEY] = f"🗑️ Indice di «{shown}» cancellato ({counts})."
            st.rerun()
        if col_no.button("❌ Annulla", key="kb_index_delete_no", use_container_width=True):
            st.session_state.pop(KB_INDEX_PENDING_KEY, None)
            st.rerun()
        return

    # rifare (v1.18.0 — anche quando lo propone «Aggiorna»: allora dice perché)
    if pending.get("why"):
        _container.info(pending["why"])
    source_type, config, problem = _rebuild_config(entry)
    if problem:
        st.session_state.pop(KB_INDEX_PENDING_KEY, None)
        _container.info(problem)
        return
    chunk_size = clamp_to_slider(
        st.session_state.get("kb_chunk_size", DEFAULT_CHUNK_SIZE),
        CHUNK_SIZE_MIN, CHUNK_SIZE_MAX, CHUNK_SIZE_STEP, DEFAULT_CHUNK_SIZE,
    )
    chunk_overlap = clamp_to_slider(
        st.session_state.get("kb_chunk_overlap", DEFAULT_CHUNK_OVERLAP),
        0, CHUNK_OVERLAP_MAX, CHUNK_OVERLAP_STEP, DEFAULT_CHUNK_OVERLAP,
    )
    new_params = f"{chunk_size}/{chunk_overlap}"
    old_params = index_info.format_params(info)
    params_text = f"chunk {new_params}" + (
        f" (ora è {old_params})" if old_params and old_params != new_params else ""
    )
    if source_type == "local":
        chunks, seconds = index_info.rebuild_estimate(
            info, chunk_size, default=get_default_seconds_per_chunk()
        )
        estimate = f"circa {chunks} chunk, {format_eta(max(5, seconds))}" if chunks else "tempo non stimabile"
    else:
        estimate = "il tempo dipende dalla wiki"
    _container.warning(
        f"🔄 Rifaccio l'indice di «{shown}» con {params_text}: {estimate}. "
        f"L'indice di adesso resta in uso finché il nuovo non è completo; "
        f"se interrompi, resta quello di adesso."
    )
    col_yes = col_no = _container
    go = col_yes.button("✅ Rifai", key="kb_index_rebuild_yes", use_container_width=True)
    if col_no.button("❌ Annulla", key="kb_index_rebuild_no", use_container_width=True):
        st.session_state.pop(KB_INDEX_PENDING_KEY, None)
        st.rerun()
    if go:
        st.session_state.pop(KB_INDEX_PENDING_KEY, None)
        st.session_state["kb_chunk_size"] = chunk_size
        st.session_state["kb_chunk_overlap"] = chunk_overlap
        _sync_source(source_type, config)


def _render_source_selector(sources: list, config: dict):
    """
    Renderizza selettore sorgenti con raggruppamento per tipo.
    Aggiunge in coda i vault types (F3) dopo le sorgenti YAML.
    """
    source_options = []
    source_map = {}

    # Sorgenti da YAML
    for source in sources:
        icon = source.get("icon", _get_type_icon(source.get("type", "local")))
        label = f"{icon} {source['name']}"
        source_options.append(label)
        source_map[label] = ("yaml", source)

    # Aggiungi opzione custom se modalità lo permette
    if config.get("mode") == "custom" or not sources:
        source_options.append("➕ Configura manualmente...")

    # Vault types in coda (F3) — sempre disponibili
    for vault_id, vault_info in VAULT_TYPES.items():
        if vault_id == "folder":
            continue
        label = f"{vault_info['icon']} {vault_info['label']}"
        source_options.append(label)
        source_map[label] = ("vault", vault_id)

    selected_label = _container.selectbox(
        "Seleziona sorgente",
        source_options,
        index=_preselect_index(source_options, source_map),
        help="Scegli una sorgente dalla configurazione"
    )

    if selected_label == "➕ Configura manualmente...":
        _render_custom_source_selector()
        return

    category, value = source_map[selected_label]

    if category == "vault":
        _render_vault_config(value)
        return

    # Sorgente YAML
    source = value
    if source.get("description"):
        _container.caption(source["description"])
    _render_source_config(source, config)


def _render_custom_source_selector():
    """
    Renderizza selettore per configurazione manuale.
    Mostra wiki types (WIKI_TYPES) e vault types (VAULT_TYPES).
    """
    type_options = []
    type_routing = {}  # label -> (category, id)

    # Wiki types esistenti
    for type_id, type_info in WIKI_TYPES.items():
        icon = type_info.get("icon", "📄")
        name = type_info.get("name", type_id)
        label = f"{icon} {name}"
        type_options.append(label)
        type_routing[label] = ("wiki", type_id)

    # Vault types (F3) — escludi 'folder' già coperto da 'local'
    for vault_id, vault_info in VAULT_TYPES.items():
        if vault_id == "folder":
            continue
        label = f"{vault_info['icon']} {vault_info['label']}"
        type_options.append(label)
        type_routing[label] = ("vault", vault_id)

    selected_type_label = _container.selectbox(
        "Tipo sorgente",
        type_options,
        index=_preselect_index(type_options, type_routing),
        help="Seleziona il tipo di sorgente documenti"
    )

    category, source_id = type_routing[selected_type_label]

    # Routing vault
    if category == "vault":
        _render_vault_config(source_id)
        return

    # Verifica disponibilità (solo per wiki types)
    if not is_source_type_available(source_id):
        missing_pkg = get_missing_package(source_id)
        _container.error(f"❌ Pacchetto `{missing_pkg}` non installato")
        _container.code(f"pip install {missing_pkg}", language="bash")
        return

    # Routing wiki types
    if source_id == "local":
        _render_local_folder_config()
    elif source_id == "mediawiki":
        _render_mediawiki_custom_config()
    elif source_id == "dokuwiki":
        _render_dokuwiki_custom_config()


def _render_source_config(source: dict, config: dict):
    """
    Renderizza configurazione per una sorgente dal file YAML.
    """
    source_type = source.get("type", "mediawiki")

    # Verifica disponibilità
    if not is_source_type_available(source_type):
        missing_pkg = get_missing_package(source_type)
        _container.error(f"❌ Pacchetto `{missing_pkg}` non installato")
        _container.code(f"pip install {missing_pkg}", language="bash")
        return

    # Ottieni config completa
    source_id = source["id"]
    adapter_config = get_source_adapter_config(
        source_id, config,
        config.get("global_settings", {})
    )

    # Per tipo "local" mostra campi configurazione
    if source_type == "local":
        _render_local_folder_from_yaml(source, adapter_config)
        return

    # v1.17.0 — l'id e il nome della sorgente si registrano con l'indice:
    # servono al menu e a «Rifai l'indice» (le credenziali no, mai)
    adapter_config["source_id"] = source_id
    adapter_config["display_name"] = source.get("name", source_id)

    # Mostra info ultimo sync se disponibile (solo per wiki)
    _show_last_sync_info(source_type, adapter_config)

    # Parametri Chunking
    _render_chunking_params(key_prefix=f"src_{source_id}",
                            source_type=source_type, source=adapter_config.get("url", ""),
                            api_path=adapter_config.get("api_path"),
                            namespaces=adapter_config.get("namespaces"))

    # Pulsante sincronizzazione
    button_label = "🔄 Sincronizza"

    if _container.button(button_label, use_container_width=True, type="primary"):
        _sync_source(source_type, adapter_config)


def _render_local_folder_from_yaml(source: dict, adapter_config: dict):
    """
    Renderizza configurazione per cartella locale da YAML.
    Permette di modificare il percorso preconfigurato.
    """
    source_id = source["id"]

    # Percorso dal YAML come default
    yaml_path = adapter_config.get("folder_path", "")
    session_key = f"kb_folder_path_{source_id}"

    # v1.17.0 — la cartella di una conversazione appena aperta, una volta
    wanted = st.session_state.get(KB_SOURCE_PRESELECT_KEY) or {}
    if wanted.get("category") == "local" and wanted.get("path") and not wanted.get("used"):
        st.session_state[session_key] = wanted["path"]
        st.session_state.pop(f"input_{session_key}", None)
        st.session_state[KB_SOURCE_PRESELECT_KEY] = {**wanted, "used": True}

    # Usa il valore in session_state se già impostato, altrimenti usa YAML
    current_path = st.session_state.get(session_key, yaml_path)

    folder_path = _container.text_input(
        "Percorso cartella",
        value=current_path,
        placeholder="/path/to/documents",
        help="Percorso assoluto alla cartella con i documenti",
        key=f"input_{session_key}"
    )
    st.session_state[session_key] = folder_path
    st.session_state["kb_folder_path"] = folder_path  # Per compatibilità

    # --- F3 Vault Support: riconoscimento automatico ---
    found_slot, vault_info = None, None
    if folder_path and Path(folder_path).is_dir():
        vault_info = detect_vault_type(folder_path)
        st.session_state[VAULT_SESSION_KEY] = vault_info
        found_slot = _container.empty()  # il numero segue il campo «Cartelle escluse», più sotto
        auto_ext = vault_info['include_ext']
    else:
        auto_ext = [".md", ".txt", ".html"]

    # Estensioni dal YAML o default
    yaml_extensions = adapter_config.get("extensions", auto_ext)
    ext_key = f"kb_extensions_{source_id}"
    saved_ext = st.session_state.get(ext_key, yaml_extensions)

    _container.markdown("**Formati file:**")
    col_ext1, col_ext2 = _container.columns(2)

    with col_ext1:
        use_md = st.checkbox(".md", value=".md" in saved_ext, key=f"ext_md_{source_id}")
        use_txt = st.checkbox(".txt", value=".txt" in saved_ext, key=f"ext_txt_{source_id}")
    with col_ext2:
        use_html = st.checkbox(".html", value=".html" in saved_ext, key=f"ext_html_{source_id}")
        use_pdf = st.checkbox(".pdf", value=".pdf" in saved_ext, key=f"ext_pdf_{source_id}")

    extensions = []
    if use_md: extensions.append(".md")
    if use_txt: extensions.append(".txt")
    if use_html: extensions.extend([".html", ".htm"])
    if use_pdf: extensions.append(".pdf")
    st.session_state[ext_key] = extensions
    st.session_state["kb_extensions"] = extensions  # Per compatibilità

    # Ricorsivo
    yaml_recursive = adapter_config.get("recursive", True)
    recursive = _container.checkbox(
        "📂 Includi sottocartelle",
        value=st.session_state.get(f"kb_recursive_{source_id}", yaml_recursive),
        key=f"recursive_{source_id}"
    )
    st.session_state[f"kb_recursive_{source_id}"] = recursive
    st.session_state["kb_recursive"] = recursive  # Per compatibilità

    exclusions = _local_exclusions(f"yaml_{source_id}", folder_path, vault_info, found_slot)

    # Parametri Chunking
    _render_chunking_params(key_prefix=f"local_{source_id}", source_type="local", source=folder_path,
                            extensions=extensions, recursive=recursive)

    # Pulsante indicizzazione
    if _container.button("🔄 Indicizza Documenti", use_container_width=True, type="primary"):
        if folder_path and Path(folder_path).is_dir() and exclusions is None:
            _container.error("❌ Prima correggi le cartelle escluse.")
        elif folder_path and Path(folder_path).is_dir():
            final_config = {
                "folder_path": folder_path,
                "extensions": extensions,
                "recursive": recursive,
                "exclude_patterns": exclusions,
            }
            st.session_state[VAULT_LAST_SYNC_KEY] = time.time()
            st.session_state[VAULT_FILE_COUNT_KEY] = len(
                list_files(folder_path, extensions, recursive, exclusions)
            )
            _sync_source("local", final_config, refresh=True)
        else:
            _container.error("❌ Percorso cartella non valido")


def _render_local_folder_config():
    """Renderizza configurazione per cartella locale (custom)."""
    folder_path = _container.text_input(
        "Percorso cartella",
        value=st.session_state.get("kb_folder_path", ""),
        placeholder="/path/to/documents",
        help="Percorso assoluto alla cartella con i documenti"
    )
    st.session_state["kb_folder_path"] = folder_path

    # --- F3 Vault Support: riconoscimento automatico ---
    found_slot, vault_info = None, None
    if folder_path and Path(folder_path).is_dir():
        vault_info = detect_vault_type(folder_path)
        st.session_state[VAULT_SESSION_KEY] = vault_info
        found_slot = _container.empty()  # il numero segue il campo «Cartelle escluse», più sotto
        auto_ext = vault_info['include_ext']
    else:
        auto_ext = [".md", ".txt", ".html"]

    # Selezione estensioni
    _container.markdown("**Formati file:**")
    col_ext1, col_ext2 = _container.columns(2)

    saved_ext = st.session_state.get("kb_extensions", auto_ext)
    with col_ext1:
        use_md = st.checkbox(".md", value=".md" in saved_ext, key="ext_md")
        use_txt = st.checkbox(".txt", value=".txt" in saved_ext, key="ext_txt")
    with col_ext2:
        use_html = st.checkbox(".html", value=".html" in saved_ext, key="ext_html")
        use_pdf = st.checkbox(".pdf", value=".pdf" in saved_ext, key="ext_pdf")

    extensions = []
    if use_md: extensions.append(".md")
    if use_txt: extensions.append(".txt")
    if use_html: extensions.extend([".html", ".htm"])
    if use_pdf: extensions.append(".pdf")
    st.session_state["kb_extensions"] = extensions

    recursive = _container.checkbox(
        "📂 Includi sottocartelle",
        value=st.session_state.get("kb_recursive", True),
        key="recursive_check"
    )
    st.session_state["kb_recursive"] = recursive

    exclusions = _local_exclusions("local", folder_path, vault_info, found_slot)

    # Parametri Chunking
    _render_chunking_params(key_prefix="local", source_type="local", source=folder_path,
                            extensions=extensions, recursive=recursive)

    # Pulsante indicizzazione
    if _container.button("🔄 Indicizza Documenti", use_container_width=True, type="primary"):
        if folder_path and Path(folder_path).is_dir() and exclusions is None:
            _container.error("❌ Prima correggi le cartelle escluse.")
        elif folder_path and Path(folder_path).is_dir():
            adapter_config = {
                "folder_path": folder_path,
                "extensions": extensions,
                "recursive": recursive,
                "exclude_patterns": exclusions,
            }
            st.session_state[VAULT_LAST_SYNC_KEY] = time.time()
            st.session_state[VAULT_FILE_COUNT_KEY] = len(
                list_files(folder_path, extensions, recursive, exclusions)
            )
            _sync_source("local", adapter_config, refresh=True)
        else:
            _container.error("❌ Percorso cartella non valido")


def _local_exclusions(prefix: str, folder_path: str, vault_info, found_slot):
    """
    v1.19.0 — Per «Percorso cartella»: il campo «Cartelle escluse» e, nel
    riquadro più sopra, il numero dei file compatibili, che segue il campo.
    Restituisce l'elenco valido, o None se il campo è da correggere (o la
    cartella non c'è).
    """
    if found_slot is None:
        return None
    counted, exclusions = _new_source_exclusions(prefix, folder_path)
    found = len(list_files(folder_path, vault_info['include_ext'], True, counted))
    found_slot.info(
        f"{vault_info['icon']} **{vault_info['label']} rilevato**  \n"
        f"{found} file compatibili trovati"
    )
    return exclusions


def _render_vault_config(vault_type: str):
    """
    Renderizza configurazione per vault (Obsidian, LogSeq, Notion Export).
    UI semplificata: percorso + conteggio automatico + chunking + pulsante.
    Estensioni e filtri sono gestiti automaticamente da VAULT_TYPES.
    """
    vault_info = {**VAULT_TYPES[vault_type], 'type': vault_type}

    session_key = f"kb_vault_path_{vault_type}"
    folder_path = _container.text_input(
        f"Percorso {vault_info['label']}",
        value=st.session_state.get(session_key, ""),
        placeholder="/path/to/vault",
        help=f"Percorso assoluto alla cartella del {vault_info['label']}",
        key=f"input_{session_key}"
    )
    st.session_state[session_key] = folder_path
    st.session_state["kb_folder_path"] = folder_path  # Per compatibilità

    exclusions, file_list = None, []
    if folder_path and Path(folder_path).is_dir():
        found_slot = _container.empty()  # il numero segue il campo «Cartelle escluse»
        counted, exclusions = _new_source_exclusions(f"vault_{vault_type}", folder_path, vault_type)
        file_list = list_files(folder_path, vault_info['include_ext'], True, counted)
        ext_str = ", ".join(vault_info['include_ext'])
        found_slot.info(
            f"{vault_info['icon']} **{vault_info['label']} rilevato**  \n"
            f"{len(file_list)} file trovati ({ext_str})"
        )
        st.session_state[VAULT_SESSION_KEY] = vault_info
    elif folder_path:
        _container.warning("⚠️ Percorso non trovato")

    # Parametri Chunking
    _render_chunking_params(key_prefix=f"vault_{vault_type}", source_type="local", source=folder_path,
                            extensions=vault_info['include_ext'], recursive=True)

    # Pulsante indicizzazione
    if _container.button(
        f"🔄 Indicizza {vault_info['label']}",
        use_container_width=True,
        type="primary"
    ):
        if folder_path and Path(folder_path).is_dir() and exclusions is None:
            _container.error("❌ Prima correggi le cartelle escluse.")
        elif folder_path and Path(folder_path).is_dir():
            adapter_config = {
                "folder_path": folder_path,
                "extensions": vault_info['include_ext'],
                "recursive": True,
                "exclude_patterns": exclusions,
            }
            st.session_state[VAULT_SESSION_KEY]    = vault_info
            st.session_state[VAULT_LAST_SYNC_KEY]  = time.time()
            st.session_state[VAULT_FILE_COUNT_KEY] = len(file_list)
            _sync_source("local", adapter_config, refresh=True)
        else:
            _container.error(f"❌ Percorso {vault_info['label']} non valido")


def _render_mediawiki_custom_config():
    """Renderizza configurazione custom per MediaWiki."""
    _container.markdown("**URL Wiki:**")
    custom_url = _container.text_input(
        "URL MediaWiki",
        value=st.session_state.get("mw_custom_url", ""),
        placeholder="https://wiki.example.com",
        help="URL base della wiki MediaWiki"
    )
    st.session_state["mw_custom_url"] = custom_url

    api_path = _container.text_input(
        "API Path",
        value=st.session_state.get("mw_api_path", "/w/api.php"),
        help="Percorso endpoint API (default: /w/api.php)"
    )
    st.session_state["mw_api_path"] = api_path

    # Opzioni avanzate
    with _container.expander("⚙️ Opzioni avanzate", expanded=False):
        mw_namespace = st.number_input(
            "Namespace", value=0, min_value=0,
            help="0 = Main (articoli normali)"
        )
        mw_max_pages = st.number_input(
            "Max pagine", value=0, min_value=0,
            help="0 = tutte le pagine"
        )
        mw_auth = st.checkbox("Richiede autenticazione")

        if mw_auth:
            mw_user = st.text_input("Username")
            mw_pass = st.text_input("Password", type="password")
        else:
            mw_user = ""
            mw_pass = ""

    # Parametri Chunking
    _render_chunking_params(key_prefix="mw_custom", source_type="mediawiki", source=custom_url,
                            api_path=api_path)

    # Pulsante sincronizzazione
    if _container.button("🔄 Sincronizza Wiki", use_container_width=True, type="primary"):
        if custom_url:
            adapter_config = {
                "url": custom_url,
                "api_path": api_path,
                "namespaces": [mw_namespace],
                "max_pages": mw_max_pages,
                "requires_auth": mw_auth,
                "username": mw_user,
                "password": mw_pass,
            }
            _sync_source("mediawiki", adapter_config)
        else:
            _container.error("❌ Specifica un URL wiki valido")


def _render_dokuwiki_custom_config():
    """Renderizza configurazione custom per DokuWiki."""
    _container.markdown("**URL Wiki:**")
    custom_url = _container.text_input(
        "URL DokuWiki",
        value=st.session_state.get("dw_custom_url", ""),
        placeholder="https://docs.example.com",
        help="URL base della wiki DokuWiki"
    )
    st.session_state["dw_custom_url"] = custom_url

    # Opzioni avanzate
    with _container.expander("⚙️ Opzioni avanzate", expanded=False):
        dw_namespace = st.text_input(
            "Namespace (opzionale)",
            value="",
            help="Lascia vuoto per tutti i namespace"
        )
        dw_max_pages = st.number_input(
            "Max pagine", value=0, min_value=0,
            help="0 = tutte le pagine", key="dw_max"
        )
        dw_auth = st.checkbox("Richiede autenticazione", key="dw_auth")

        if dw_auth:
            dw_user = st.text_input("Username", key="dw_user")
            dw_pass = st.text_input("Password", type="password", key="dw_pass")
        else:
            dw_user = ""
            dw_pass = ""

    # Parametri Chunking
    _render_chunking_params(key_prefix="dw_custom", source_type="dokuwiki", source=custom_url,
                            namespaces=[dw_namespace] if dw_namespace else [])

    # Pulsante sincronizzazione
    if _container.button("🔄 Sincronizza DokuWiki", use_container_width=True, type="primary"):
        if custom_url:
            adapter_config = {
                "url": custom_url,
                "namespaces": [dw_namespace] if dw_namespace else [],
                "max_pages": dw_max_pages,
                "requires_auth": dw_auth,
                "username": dw_user,
                "password": dw_pass,
            }
            _sync_source("dokuwiki", adapter_config)
        else:
            _container.error("❌ Specifica un URL wiki valido")


def _show_indexing_eta(source_type: str, config: dict):
    """
    Mostra la stima del tempo di sincronizzazione di una wiki: usa max_pages
    (se impostato) e considera anche il delay HTTP. Senza max_pages mostra un
    avviso generico.

    v1.16.3 — per cartelle e vault la stima non si fa più qui dai file: la fa
    l'indicizzazione dai chunk, dopo averli tagliati (vedi _show_local_plan).
    """
    model_tag = get_active_model_tag()
    short_model = model_tag.rsplit("/", 1)[-1] if "/" in model_tag else model_tag

    # ---- MediaWiki / DokuWiki ----
    if source_type in ("mediawiki", "dokuwiki"):
        max_pages = int(config.get("max_pages", 0) or 0)
        request_delay = float(config.get("request_delay", 0.5) or 0.5)

        if max_pages > 0:
            spp = get_seconds_per_wiki_page(request_delay)
            eta_sec = max(10, int(max_pages * spp))
            _container.info(
                f"🌐 **{max_pages} pagine wiki** (max)  \n"
                f"⏱️ Tempo stimato: **{format_eta(eta_sec)}** "
                f"(modello: `{short_model}`, delay HTTP: {request_delay}s)  \n"
                f"💡 Il throttling HTTP è dominante, l'embedding è veloce"
            )
        else:
            _container.warning(
                "⚠️ **Numero pagine non limitato** — durata variabile\n\n"
                "Imposta un `max_pages` nei parametri avanzati per una stima affidabile."
            )
        return


def _show_local_plan(slot, n_documents: int, n_chunks: int, eta_seconds: float, resumed: bool = False):
    """
    v1.16.3 — La stima per cartelle e vault, dai chunk e non dai file: leggere
    e tagliare costa poco, poi chunk × secondi a chunk (tarati sull'ultima
    indicizzazione registrata, se c'è).
    """
    model_tag = get_active_model_tag()
    short_model = model_tag.rsplit("/", 1)[-1] if "/" in model_tag else model_tag
    what = "chunk** che mancano" if resumed else "chunk** da indicizzare"
    slot.info(
        f"📁 **{n_documents} documenti**, **{n_chunks} {what}  \n"
        f"⏱️ Tempo stimato: **{format_eta(max(5, eta_seconds))}** "
        f"(modello: `{short_model}`)  \n"
        f"💡 CPU al 100% durante l'embedding — è normale, non chiudere l'app"
    )


def _refresh_source(kb_manager, adapter) -> bool:
    """
    v1.19.1 — Il pulsante della sorgente nuova su una cartella che ha già un
    indice fatto con gli stessi parametri: fa un «Aggiorna» (solo i file
    nuovi, cambiati e tolti) e mette in uso quell'indice. Stessa barra, stesso
    riepilogo e stesse protezioni di «Aggiorna». Restituisce False se non è il
    caso di aggiornare: allora chi chiama indicizza per intero, come prima.
    """
    plan_slot = _container.empty()
    progress_bar = _container.progress(0, text="🔎 Confronto la cartella con l'indice…")

    def _ui_progress(status: str, frac: float):
        progress_bar.progress(min(frac, 1.0), text=status)

    def _ui_plan(counts: dict, n_chunks: int, eta_seconds: float):
        work = (
            f"{index_info.thousands(n_chunks)} chunk da ricalcolare, {format_eta(max(1, eta_seconds))}"
            if n_chunks else "nessun chunk da ricalcolare"
        )
        plan_slot.info(f"🔎 Trovati: {index_info.found_text(counts)}  \n⏱️ {work}")

    result = kb_manager.refresh_source(
        adapter, kb_manager.chunker, progress_callback=_ui_progress, plan_callback=_ui_plan
    )
    status = result["status"]
    progress_bar.empty()
    plan_slot.empty()
    if status == "full":
        return False
    if status in ("done", "nothing", "confirm"):
        # l'indice aggiornato è quello in uso: il menu lo segue al giro dopo
        st.session_state.pop(KB_CONVERSATION_NOTICE_KEY, None)
        st.session_state.pop(KB_SOURCE_PRESELECT_KEY, None)
        st.session_state.pop(KB_INDEX_PENDING_KEY, None)
        if status == "confirm":
            # più della metà dei file non si trova più: si chiede, sotto l'indice
            st.session_state[KB_INDEX_PENDING_KEY] = {
                "action": "update_confirm", "name": result["name"], "message": result["message"],
            }
        else:
            st.session_state.pop(KB_EXCLUSIONS_NOTE_KEY, None)
            message = result["message"]
            if status == "nothing":
                message += f" (controllo fatto in {index_info.format_seconds(result.get('seconds', 0))})"
            st.session_state[KB_INDEX_DONE_KEY] = message
            st.session_state[KB_INDEX_WARN_KEY] = result.get("pdf_notice")
        _close_new_source()
        st.rerun()
    if status == "error":
        # può essersi fermato a metà: si riparte, come per «Aggiorna»
        st.session_state[KB_INDEX_FAIL_KEY] = result["message"]
        st.rerun()
    _container.warning(result["message"])
    return True


def _sync_source(source_type: str, config: dict, refresh: bool = False):
    """
    Sincronizza una sorgente creando l'adapter appropriato.

    v1.19.1 — con `refresh` (i pulsanti di «Indicizza una sorgente nuova» per
    cartelle e vault): se la cartella ha già un indice fatto con gli stessi
    parametri e lo stesso modello, lo aggiorna invece di rifarlo. «Rifai» non
    lo passa: rifà sempre.
    """
    kb_manager: KnowledgeBaseManager = st.session_state["kb_manager"]

    # Aggiorna parametri chunking
    kb_manager.chunker = TextChunker(
        chunk_size=st.session_state.get("kb_chunk_size", DEFAULT_CHUNK_SIZE),
        chunk_overlap=st.session_state.get("kb_chunk_overlap", DEFAULT_CHUNK_OVERLAP)
    )

    # 🔒 H1d — blocco SSRF wiki: messaggio in UI prima di istanziare
    # l'adapter (il blocco di sicurezza vero è dentro connect())
    if source_type in ("mediawiki", "dokuwiki"):
        blocked, reason = is_blocked(config.get("url", ""))
        if blocked:
            _container.error(f"🔒 Connessione bloccata per sicurezza: {reason}")
            return

    # Crea adapter in base al tipo
    if source_type == "local":
        adapter = LocalFolderAdapter(config)
    elif source_type == "mediawiki":
        adapter = MediaWikiAdapter(config)
    elif source_type == "dokuwiki":
        adapter = DokuWikiAdapter(config)
    else:
        _container.error(f"❌ Tipo sorgente non supportato: {source_type}")
        return

    kb_manager.set_adapter(adapter)

    if refresh and source_type == "local" and _refresh_source(kb_manager, adapter):
        return

    # Stima del tempo prima dell'indicizzazione: per le wiki dalle pagine
    # (v1.15.0); per cartelle e vault dai chunk, appena tagliati (v1.16.3)
    plan_slot = _container.empty()
    if source_type != "local":
        _show_indexing_eta(source_type, config)

    # Indicizza con progress bar
    progress_bar = _container.progress(0, text="🔄 Avvio sincronizzazione...")

    def _ui_progress(status: str, frac: float):
        progress_bar.progress(min(frac, 1.0), text=status)

    def _ui_plan(n_documents: int, n_chunks: int, eta_seconds: float):
        if source_type == "local":
            _show_local_plan(plan_slot, n_documents, n_chunks, eta_seconds)

    started = time.monotonic()
    success = kb_manager.index_documents(progress_callback=_ui_progress, plan_callback=_ui_plan)

    if success:
        progress_bar.progress(1.0, text="✅ Indicizzazione completata!")
        # v1.16.3 — si riparte da capo, così banner, statistiche e avvisi
        # dicono subito l'indice nuovo; l'esito si legge al giro dopo
        stats = kb_manager.get_stats()
        st.session_state[KB_INDEX_DONE_KEY] = (
            f"✅ Indicizzazione completata: "
            f"{index_info.counts_text(stats.get('document_count', 0), stats.get('chunk_count', 0))} "
            f"in {format_remaining(time.monotonic() - started).lstrip('~')}"
        )
        st.session_state[KB_INDEX_WARN_KEY] = index_info.pdf_notice(stats.get("index"))
        st.session_state.pop(KB_CONVERSATION_NOTICE_KEY, None)
        st.session_state.pop(KB_SOURCE_PRESELECT_KEY, None)
        st.session_state.pop(KB_EXCLUSIONS_NOTE_KEY, None)
        _close_new_source()
        # v1.17.0 — l'indice appena fatto è quello in uso: il menu e lo stato
        # del vault lo seguono al giro dopo
        st.rerun()
    else:
        progress_bar.empty()
        plan_slot.empty()
        _emb_err = getattr(kb_manager.vector_store, "embedding_error", None)
        if _emb_err:
            # v1.16.1 — senza il modello non si indicizza: la KB vecchia resta com'è
            _container.error(f"{_emb_err}  \nIndicizzazione non fatta.")
        else:
            fields = index_info.adapter_fields(adapter)
            final = index_info.collection_name(fields["source_type"], fields["key"])
            if any(i["final"] == final for i in kb_manager.list_interrupted()):
                # v1.18.0 — quello che era già scritto non si butta più
                _container.error(
                    "❌ Errore indicizzazione: si è fermata a metà. Quello che era già scritto è "
                    "salvato: al prossimo clic trovi «▶️ Riprendi» in cima al pannello."
                )
            else:
                _container.error("❌ Errore indicizzazione")


def _show_last_sync_info(source_type: str, config: dict):
    """Mostra info ultimo sync se disponibile."""
    if source_type == "local":
        return

    try:
        if source_type == "mediawiki":
            adapter = MediaWikiAdapter(config)
        elif source_type == "dokuwiki":
            adapter = DokuWikiAdapter(config)
        else:
            return

        last_sync = adapter.get_last_sync_info()
        if last_sync:
            sync_time = datetime.fromisoformat(last_sync.get("timestamp", ""))
            _container.caption(f"🕐 Ultimo sync: {sync_time.strftime('%d/%m/%Y %H:%M')}")
            _container.caption(f"📄 Pagine: {last_sync.get('loaded_pages', 'N/A')}")
    except:
        pass


def _render_chunking_params(key_prefix: str, source_type: str = None, source: str = None,
                            api_path: str = None, namespaces=None,
                            extensions=None, recursive=None):
    """
    Renderizza parametri di chunking e, sotto, la riga che dice se la sorgente
    scritta ha già un indice (v1.17.0) e, per cartelle e vault, se il pulsante
    lo aggiornerà o lo rifarà (v1.19.1: servono estensioni e sottocartelle).
    """
    with _container.expander("⚙️ Parametri Chunking", expanded=False):
        st.caption("Controlla come i documenti vengono suddivisi")

        chunk_size = st.slider(
            "Dimensione chunk (caratteri)",
            min_value=CHUNK_SIZE_MIN,
            max_value=CHUNK_SIZE_MAX,
            value=clamp_to_slider(
                st.session_state.get("kb_chunk_size", DEFAULT_CHUNK_SIZE),
                CHUNK_SIZE_MIN, CHUNK_SIZE_MAX, CHUNK_SIZE_STEP, DEFAULT_CHUNK_SIZE,
            ),
            step=CHUNK_SIZE_STEP,
            key=f"{key_prefix}_chunk_size",
            help=(
                "Dimensione massima di ogni chunk. Il modello che prepara il testo "
                "per la ricerca (l'embedder) legge al massimo 512 token per chunk, "
                "circa 1.500–1.800 caratteri in italiano: quello che viene dopo non "
                "entra nella ricerca. Con 1200 non si perde niente; per questo il "
                "cursore si ferma a 1600."
            ),
        )
        st.session_state["kb_chunk_size"] = chunk_size

        chunk_overlap = st.slider(
            "Overlap (caratteri)",
            min_value=0,
            max_value=CHUNK_OVERLAP_MAX,
            value=clamp_to_slider(
                st.session_state.get("kb_chunk_overlap", DEFAULT_CHUNK_OVERLAP),
                0, CHUNK_OVERLAP_MAX, CHUNK_OVERLAP_STEP, DEFAULT_CHUNK_OVERLAP,
            ),
            step=CHUNK_OVERLAP_STEP,
            key=f"{key_prefix}_chunk_overlap",
            help="Sovrapposizione tra chunk consecutivi"
        )
        st.session_state["kb_chunk_overlap"] = chunk_overlap

        st.caption(f"📊 Ratio overlap: {chunk_overlap/chunk_size*100:.0f}%")

    _render_new_source_note(source_type, source, api_path, namespaces, chunk_size, chunk_overlap,
                            extensions, recursive)


def _render_new_source_note(source_type, source, api_path, namespaces, chunk_size: int, chunk_overlap: int,
                            extensions=None, recursive=None):
    """
    v1.17.0 — Prima del pulsante: se la sorgente scritta ha già un indice lo
    dice (non se ne fa un doppione); se no, dice che gli altri indici restano.
    (La riga «l'indice di X verrà sostituito» della 1.16.3 non c'è più:
    indicizzare una sorgente non tocca le altre.)

    v1.19.1 — per cartelle e vault dice quale delle due cose farà il pulsante:
    «verrà aggiornato, solo i file cambiati» se chunk, estensioni,
    sottocartelle e modello sono quelli dell'indice che c'è; altrimenti «verrà
    rifatto, perché è cambiato: …», con la stima del tempo.
    """
    kb_manager: KnowledgeBaseManager = st.session_state.get("kb_manager")
    if not kb_manager or not (source or "").strip():
        return
    key = index_info.source_key(source_type, source, api_path=api_path, namespaces=namespaces)
    plan, estimate = None, None
    if source_type == "local" and extensions is not None:
        plan = kb_manager.new_source_plan(source, {
            "chunk_size": chunk_size, "chunk_overlap": chunk_overlap,
            "extensions": list(extensions), "recursive": recursive,
        })
        if plan["mode"] == "rebuild" and plan.get("entry"):
            chunks, seconds = index_info.rebuild_estimate(
                plan["entry"].get("info") or {}, chunk_size, default=get_default_seconds_per_chunk()
            )
            if chunks:
                estimate = f"circa {index_info.thousands(chunks)} chunk, {format_eta(max(5, seconds))}"
    text = index_info.new_source_note(
        kb_manager.list_indexes(), source_type, key, chunk_size, chunk_overlap,
        plan=plan, estimate=estimate,
    )
    if text:
        _container.caption(text)
    # v1.18.0 — se di questa sorgente c'è un'indicizzazione a metà
    final = index_info.collection_name(source_type, key) if key else None
    if final and any(i["final"] == final for i in kb_manager.list_interrupted()):
        _container.caption(
            "⏸️ Di questa sorgente c'è un'indicizzazione rimasta a metà: «▶️ Riprendi», in cima "
            "al pannello, la continua. Il pulsante qui sotto invece riparte da capo."
        )


def _render_kb_stats(entry: dict):
    """Le statistiche dell'indice scelto nel menu «Indice in uso»."""
    info = entry.get("info") or {}
    chunk_count = entry.get("chunk_count", 0)

    col_s1, col_s2 = _container.columns(2)
    col_s1.metric("📄 Documenti", entry.get("document_count", 0))
    col_s2.metric("📦 Chunks", chunk_count)

    # v1.17.0 — un indice fatto con un altro modello degli embedding non si
    # azzera più in silenzio: resta, e si dice che è da rifare
    if entry.get("stale"):
        _container.warning(index_info.stale_text(entry, get_active_model_tag()))

    # v1.16.3 — di che cosa è fatto l'indice: sorgente, data, parametri
    if index_info.is_recorded(info):
        _container.caption(
            f"📁 Sorgente: **{index_info.source_name(info)}**",
            help=str(info["source"]),
        )
    else:
        _container.caption(
            "📁 Sorgente: non registrata",
            help="Indice costruito prima della versione 1.16.3: funziona, "
                 "ma sorgente, data e parametri non sono stati registrati. "
                 "Si può interrogare e cancellare; per averli, indicizza la sua "
                 "cartella da «Indicizza una sorgente nuova».",
        )
    when_params = index_info.when_params_text(info)
    _container.caption(f"🕐 {when_params[0].upper()}{when_params[1:]}")
    # v1.18.0 — il riepilogo dell'ultimo «Aggiorna» resta in vista
    if info.get("last_update"):
        _container.caption(f"🔄 Ultimo aggiornamento: {info['last_update']}")
    if info.get("updating"):
        _container.caption(
            "⚠️ L'ultimo aggiornamento è rimasto a metà: l'indice si può interrogare; "
            "premi «🔄 Aggiorna» per finirlo."
        )
    _render_pdf_skipped(info)
    over_text = index_info.over_limit_text(info, chunk_count)
    if over_text:
        _container.caption(
            f"✂️ {over_text}",
            help=f"L'embedder legge al massimo {info.get('token_limit', 512)} token "
                 f"per chunk. Il testo intero del chunk arriva comunque al modello "
                 f"quando il chunk viene trovato; è la ricerca che non ne vede la coda. "
                 f"Con chunk da 1200 caratteri non succede.",
        )

    kb_manager: KnowledgeBaseManager = st.session_state.get("kb_manager")
    if kb_manager and kb_manager.vector_store.use_chromadb:
        _container.caption("💾 Storage: ChromaDB (persistente)")
    else:
        _container.caption("⚠️ Storage: Memoria (temporaneo)")

    # v1.15.0 — modello embedding con cui è fatto l'indice
    emb_model = entry.get("embedding_model")
    if emb_model:
        if emb_model == "chromadb_default":
            _container.caption("🔤 Embedding: ChromaDB default (MiniLM-L6, EN)")
        else:
            short_name = emb_model.rsplit("/", 1)[-1]
            _container.caption(f"🌍 Embedding: `{short_name}`")
    elif kb_manager and kb_manager.vector_store.use_chromadb:
        _container.caption("⚠️ Embedding: non registrato (indice fatto prima della 1.15.0)")


def _render_pdf_skipped(info: dict):
    """
    v1.19.1 — I PDF che non sono entrati nell'indice restano in vista: una
    riga con il numero («2 PDF senza testo, non indicizzati») che si apre sui
    nomi e su che cosa fare. Numero e nomi sono registrati con l'indice e si
    aggiornano a ogni «Aggiorna»; se non ce ne sono la riga non compare.
    """
    text = index_info.pdf_counts_text(info)
    if not text:
        return
    skipped = index_info.pdf_skipped(info)
    with _container.expander(f"⚠️ {text}", expanded=False):
        for key, title, advice in (
            ("no_text", "Senza testo (solo immagini, come una scansione)", index_info.PDF_ADVICE),
            ("unreadable", "Non letti (rovinati o protetti)",
             "Prova ad aprirli con un lettore di PDF: se non si aprono nemmeno lì sono da rifare; "
             "se chiedono una password, salvane una copia senza."),
        ):
            item = skipped[key]
            if not item["count"]:
                continue
            st.caption(f"**{title}:**")
            st.caption("  \n".join(f"`{name}`" for name in item["names"]))
            rest = item["count"] - len(item["names"])
            if rest > 0:
                st.caption(f"…e {'altro' if rest == 1 else 'altri'} {index_info.thousands(rest)}.")
            st.caption(advice)
        st.caption("L'elenco si aggiorna a ogni «🔄 Aggiorna».")


def _render_rag_params():
    """Quanti chunk si danno al modello per ogni domanda."""
    _container.markdown("#### ⚙️ Parametri RAG")
    top_k = _container.slider(
        "Documenti per query",
        1, TOP_K_MAX,
        clamp_to_slider(
            st.session_state.get("rag_top_k", DEFAULT_TOP_K_RESULTS),
            1, TOP_K_MAX, 1, DEFAULT_TOP_K_RESULTS,
        ),
        help="Quanti chunk si danno al modello per ogni domanda. Con chunk più "
             "corti ne servono di più per la stessa quantità di testo: 12 chunk "
             "da 1200 caratteri sono circa come 8 da 2000.",
    )
    st.session_state["rag_top_k"] = top_k


def _get_type_icon(source_type: str) -> str:
    """Ritorna icona per tipo sorgente."""
    type_info = WIKI_TYPES.get(source_type, {})
    return type_info.get("icon", "📄")
