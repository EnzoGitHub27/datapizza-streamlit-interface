# ui/sidebar/knowledge_base.py
# DeepAiUG v1.12.0 - Sidebar: Configurazione Knowledge Base Multi-Tipo
# ============================================================================
# 🆕 v1.12.0: container parameter per supporto st.expander
# ============================================================================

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
from rag.vault import detect_vault_type, scan_vault_files
from rag.embeddings import (
    get_seconds_per_wiki_page,
    format_eta,
    format_remaining,
    get_active_model_tag,
)
from rag import index_info
import time

# v1.16.3 — chiavi di sessione: l'avviso lasciato dall'apertura di una
# conversazione (ui/sidebar/conversations.py) e l'esito dell'ultima
# indicizzazione, mostrato al giro dopo
KB_CONVERSATION_NOTICE_KEY = "kb_conversation_notice"
KB_INDEX_DONE_KEY = "kb_index_done"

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
    if Path(folder).is_dir():
        vault_info = detect_vault_type(folder)
    else:
        vault_info = {**VAULT_TYPES["folder"], "type": "folder"}
    when = index_info.indexed_at(info)
    st.session_state[VAULT_SESSION_KEY] = vault_info
    st.session_state[VAULT_LAST_SYNC_KEY] = when.timestamp() if when else time.time()
    st.session_state[VAULT_FILE_COUNT_KEY] = int(info.get("documents", 0) or 0)
    return True

# Container di modulo — settato da render_knowledge_base_config()
_container = None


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

    # v1.16.3 — l'esito dell'ultima indicizzazione, e l'avviso lasciato
    # dall'apertura di una conversazione la cui cartella non è nell'indice
    done = st.session_state.pop(KB_INDEX_DONE_KEY, None)
    if done:
        _container.success(done)
    notice = st.session_state.get(KB_CONVERSATION_NOTICE_KEY)
    if notice:
        _container.warning(notice)

    # Carica config sorgenti
    sources_config = load_wiki_config()

    # Determina modalità
    if sources_config:
        mode = sources_config.get("mode", "selectable")
        available_sources = get_available_sources(sources_config)
    else:
        mode = "custom"
        available_sources = []

    # ========== SELEZIONE TIPO SORGENTE ==========
    _container.markdown("#### 📁 Sorgente Documenti")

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

    # Statistiche Knowledge Base
    _render_kb_stats()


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

    # Mostra info ultimo sync se disponibile (solo per wiki)
    _show_last_sync_info(source_type, adapter_config)

    # Parametri Chunking
    _render_chunking_params(key_prefix=f"src_{source_id}",
                            source_type=source_type, source=adapter_config.get("url", ""))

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
    if folder_path and Path(folder_path).exists():
        vault_info = detect_vault_type(folder_path)
        st.session_state[VAULT_SESSION_KEY] = vault_info
        _container.info(
            f"{vault_info['icon']} **{vault_info['label']} rilevato**  \n"
            f"{len(scan_vault_files(folder_path, vault_info))} file compatibili trovati"
        )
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

    # Parametri Chunking
    _render_chunking_params(key_prefix=f"local_{source_id}", source_type="local", source=folder_path)

    # Pulsante indicizzazione
    if _container.button("🔄 Indicizza Documenti", use_container_width=True, type="primary"):
        if folder_path and Path(folder_path).exists():
            final_config = {
                "folder_path": folder_path,
                "extensions": extensions,
                "recursive": recursive
            }
            st.session_state[VAULT_LAST_SYNC_KEY] = time.time()
            st.session_state[VAULT_FILE_COUNT_KEY] = len(scan_vault_files(
                folder_path,
                st.session_state.get(VAULT_SESSION_KEY, {'include_ext': extensions, 'exclude_patterns': []})
            ))
            _sync_source("local", final_config)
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
    if folder_path and Path(folder_path).exists():
        vault_info = detect_vault_type(folder_path)
        st.session_state[VAULT_SESSION_KEY] = vault_info
        _container.info(
            f"{vault_info['icon']} **{vault_info['label']} rilevato**  \n"
            f"{len(scan_vault_files(folder_path, vault_info))} file compatibili trovati"
        )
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

    # Parametri Chunking
    _render_chunking_params(key_prefix="local", source_type="local", source=folder_path)

    # Pulsante indicizzazione
    if _container.button("🔄 Indicizza Documenti", use_container_width=True, type="primary"):
        if folder_path and Path(folder_path).exists():
            adapter_config = {
                "folder_path": folder_path,
                "extensions": extensions,
                "recursive": recursive
            }
            st.session_state[VAULT_LAST_SYNC_KEY] = time.time()
            st.session_state[VAULT_FILE_COUNT_KEY] = len(scan_vault_files(
                folder_path,
                st.session_state.get(VAULT_SESSION_KEY, {'include_ext': extensions, 'exclude_patterns': []})
            ))
            _sync_source("local", adapter_config)
        else:
            _container.error("❌ Percorso cartella non valido")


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

    if folder_path and Path(folder_path).exists():
        file_list = scan_vault_files(folder_path, vault_info)
        ext_str = ", ".join(vault_info['include_ext'])
        _container.info(
            f"{vault_info['icon']} **{vault_info['label']} rilevato**  \n"
            f"{len(file_list)} file trovati ({ext_str})"
        )
        st.session_state[VAULT_SESSION_KEY] = vault_info
    elif folder_path:
        _container.warning("⚠️ Percorso non trovato")

    # Parametri Chunking
    _render_chunking_params(key_prefix=f"vault_{vault_type}", source_type="local", source=folder_path)

    # Pulsante indicizzazione
    if _container.button(
        f"🔄 Indicizza {vault_info['label']}",
        use_container_width=True,
        type="primary"
    ):
        if folder_path and Path(folder_path).exists():
            file_list = scan_vault_files(folder_path, vault_info)
            adapter_config = {
                "folder_path": folder_path,
                "extensions": vault_info['include_ext'],
                "recursive": True,
                "exclude_patterns": vault_info['exclude_patterns']
            }
            st.session_state[VAULT_SESSION_KEY]    = vault_info
            st.session_state[VAULT_LAST_SYNC_KEY]  = time.time()
            st.session_state[VAULT_FILE_COUNT_KEY] = len(file_list)
            _sync_source("local", adapter_config)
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
    _render_chunking_params(key_prefix="mw_custom", source_type="mediawiki", source=custom_url)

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
    _render_chunking_params(key_prefix="dw_custom", source_type="dokuwiki", source=custom_url)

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


def _show_local_plan(slot, n_documents: int, n_chunks: int, eta_seconds: float):
    """
    v1.16.3 — La stima per cartelle e vault, dai chunk e non dai file: leggere
    e tagliare costa poco, poi chunk × secondi a chunk (tarati sull'ultima
    indicizzazione registrata, se c'è).
    """
    model_tag = get_active_model_tag()
    short_model = model_tag.rsplit("/", 1)[-1] if "/" in model_tag else model_tag
    slot.info(
        f"📁 **{n_documents} documenti**, **{n_chunks} chunk** da indicizzare  \n"
        f"⏱️ Tempo stimato: **{format_eta(max(5, eta_seconds))}** "
        f"(modello: `{short_model}`)  \n"
        f"💡 CPU al 100% durante l'embedding — è normale, non chiudere l'app"
    )


def _sync_source(source_type: str, config: dict):
    """
    Sincronizza una sorgente creando l'adapter appropriato.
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
        st.session_state.pop(KB_CONVERSATION_NOTICE_KEY, None)
        # l'ora della sincronizzazione del vault è quella registrata con l'indice
        when = index_info.indexed_at(stats.get("index") or {})
        if when and st.session_state.get(VAULT_LAST_SYNC_KEY):
            st.session_state[VAULT_LAST_SYNC_KEY] = when.timestamp()
        st.rerun()
    else:
        progress_bar.empty()
        plan_slot.empty()
        _emb_err = getattr(kb_manager.vector_store, "embedding_error", None)
        if _emb_err:
            # v1.16.1 — senza il modello non si indicizza: la KB vecchia resta com'è
            _container.error(f"{_emb_err}  \nIndicizzazione non fatta.")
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


def _render_chunking_params(key_prefix: str, source_type: str = None, source: str = None):
    """
    Renderizza parametri di chunking e, sotto, le righe che confrontano la
    sorgente e i cursori con l'indice che c'è già (v1.16.3).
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

    _render_index_notes(source_type, source, chunk_size, chunk_overlap)


def _render_index_notes(source_type, source, chunk_size: int, chunk_overlap: int):
    """
    v1.16.3 — Prima del pulsante: se si sta per sostituire l'indice di
    un'altra sorgente, o se i cursori sono diversi dai valori con cui l'indice
    è stato costruito, una riga lo dice.
    """
    kb_manager: KnowledgeBaseManager = st.session_state.get("kb_manager")
    if not kb_manager:
        return
    for _level, text in index_info.index_notes(
        kb_manager.get_stats(), source_type, source, chunk_size, chunk_overlap
    ):
        # una riga, non un riquadro: dopo un riavvio la sorgente scelta nel
        # menu può non essere quella dell'indice, e non è un errore
        _container.caption(text)


def _render_kb_stats():
    """Renderizza statistiche Knowledge Base."""
    kb_manager: KnowledgeBaseManager = st.session_state.get("kb_manager")
    indexed = bool(kb_manager and kb_manager.is_indexed())
    stats = kb_manager.get_stats() if indexed else {}
    info = stats.get("index") or {}

    # v1.16.3 — dopo un riavvio lo stato del vault si ricostruisce dai dati
    # registrati con l'indice, senza reindicizzare
    if indexed and not st.session_state.get(VAULT_LAST_SYNC_KEY):
        restore_vault_state(info)

    # --- F3 Vault Support: stato vault attivo ---
    vault_attivo = st.session_state.get(VAULT_SESSION_KEY)
    ultima_sync  = st.session_state.get(VAULT_LAST_SYNC_KEY, 0)
    n_file_kb    = st.session_state.get(VAULT_FILE_COUNT_KEY, 0)

    if vault_attivo and ultima_sync:
        sync_str = datetime.fromtimestamp(ultima_sync).strftime('%d/%m/%Y %H:%M')
        _container.success(
            f"{vault_attivo['icon']} **{vault_attivo['label']} attivo**  \n"
            f"Ultima sync: {sync_str}  |  {n_file_kb} file indicizzati"
        )

    if indexed:
        _container.markdown("#### 📊 Statistiche")

        col_s1, col_s2 = _container.columns(2)
        col_s1.metric("📄 Documenti", stats.get("document_count", 0))
        col_s2.metric("📦 Chunks", stats.get("chunk_count", 0))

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
                     "Alla prossima indicizzazione ci saranno.",
            )
        when_params = index_info.when_params_text(info)
        _container.caption(f"🕐 {when_params[0].upper()}{when_params[1:]}")
        over_text = index_info.over_limit_text(info, stats.get("chunk_count", 0))
        if over_text:
            _container.caption(
                f"✂️ {over_text}",
                help=f"L'embedder legge al massimo {info.get('token_limit', 512)} token "
                     f"per chunk. Il testo intero del chunk arriva comunque al modello "
                     f"quando il chunk viene trovato; è la ricerca che non ne vede la coda. "
                     f"Con chunk da 1200 caratteri non succede.",
            )

        if stats.get("using_chromadb"):
            _container.caption("💾 Storage: ChromaDB (persistente)")
        else:
            _container.caption("⚠️ Storage: Memoria (temporaneo)")

        # v1.15.0 — modello embedding effettivamente attivo nella collection
        emb_model = stats.get("embedding_model")
        if emb_model:
            if emb_model == "chromadb_default":
                _container.caption("🔤 Embedding: ChromaDB default (MiniLM-L6, EN)")
            else:
                short_name = emb_model.rsplit("/", 1)[-1]
                _container.caption(f"🌍 Embedding: `{short_name}`")
        else:
            _container.caption(
                "⚠️ Embedding: legacy (pre-1.15.0) — re-indicizza per usare e5"
            )

        # Parametri RAG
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
    else:
        _container.info("💡 Configura una sorgente e sincronizza per iniziare")


def _get_type_icon(source_type: str) -> str:
    """Ritorna icona per tipo sorgente."""
    type_info = WIKI_TYPES.get(source_type, {})
    return type_info.get("icon", "📄")
