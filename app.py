# app.py
# DeepAiUG v1.9.0 - Entry Point
# ============================================================================
# Interfaccia Streamlit modulare per LLM con:
# - Ollama locale / Remote / Cloud providers
# - Knowledge Base RAG (LocalFolder + MediaWiki + DokuWiki)
# - Export conversazioni (MD, JSON, TXT, PDF)
# - Persistenza conversazioni
# - v1.5.0: File Upload in Chat (Privacy-First)
# - v1.5.0: Privacy Warning per passaggio Local→Cloud con documenti
# - v1.6.0: Streaming responses
# - v1.6.1: Bottoni socratici (Genera alternative)
# - v1.8.0: UI Socratica completa (Confuta, Rifletti, Toggle Mode)
# ============================================================================

import logging
from datetime import datetime
import streamlit as st

# ADR-0001 - Vision local-only
from datapizza.type import TextBlock

# ============================================================================
# CONFIG & CONSTANTS
# ============================================================================

from config import (
    VERSION,
    DEFAULT_CHUNK_SIZE,
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_TOP_K_RESULTS,
    DEFAULT_SOCRATIC_MODE,  # v1.8.0
    DEFAULT_SESSION_MAP_MODE,           # v1.10.0
    SESSION_MAP_NUDGE_THRESHOLD,        # v1.10.0
    SESSION_MAP_PROGRESSIVE_VISIBLE_AFTER,  # v1.10.0
    APP_TITLE,              # v1.10.0 - Branding
    APP_ICON,               # v1.10.0 - Branding
    APP_SUBTITLE,           # v1.10.0 - Branding
    NEWS_BANNER_ENABLED,    # v1.10.0 - Branding
    NEWS_BANNER_TEXT,        # v1.10.0 - Branding
    NEWS_BANNER_VERSION,    # v1.10.0 - Branding
    VAULT_SESSION_KEY,      # v1.14.2 - vault_used flag
    VAULT_LAST_SYNC_KEY,    # v1.14.2 - vault_used flag
)

# ============================================================================
# CORE
# ============================================================================

from core import (
    create_client,
    build_media_blocks,
    get_local_ollama_models,
    save_conversation,
    generate_conversation_id,
    get_conversation_history,
    create_message,
    estimate_tokens,
    KB_METADATA_DEFAULT,
    search_chat_kb,
    reindex_all_chat_kb,
    get_kb_chat_stats,
    conversation_models,  # v1.15.4
    delete_conversation,  # v1.16.0
)
from core.conversation import mark_send_failed, classify_send_error, SEND_EMPTY  # v1.16.0
from core.llm_client import reasoning_effort_for, EmptyModelAnswer  # v1.16.2

# 🆕 v1.5.0 - File processors
from core.file_processors import get_attachment_names
from core.url_validator import is_blocked, classify_url
from core.egress import classify_destination, outside_label  # v1.16.0 P2
from core.pii_guard import PIIGuardBlocked, hybrid_error_message  # v1.16.0 P6, v1.16.1
from core.pii_memory import PIISessionMemory  # v1.16.0 giro 7b
from config.hybrid_settings import load_hybrid_settings, HybridSettingsError  # v1.16.0 P5

# 🛡️ v1.16.0 — Ambiente ibrido (security_settings.yaml, sezione hybrid:).
# Spento per default: create_client() resta quello della 1.15.4.
try:
    HYBRID = load_hybrid_settings()
    HYBRID_ERROR = None
except HybridSettingsError as _hybrid_exc:
    HYBRID = None
    HYBRID_ERROR = str(_hybrid_exc)


# letto dagli avvisi della sidebar e dal dialogo privacy (decisione 4)
st.session_state["hybrid_pii_active"] = bool(HYBRID and HYBRID.pii.enabled)


def _pii_memory():
    """giro 7b — i valori già tolti in questa sessione (solo in memoria, mai salvati)."""
    if "_pii_memory" not in st.session_state:
        st.session_state["_pii_memory"] = PIISessionMemory()
    return st.session_state["_pii_memory"]


def _answer_extra(client, destination) -> dict:
    """Metadati della risposta: niente valori, solo stato (v1.16.0)."""
    extra = {}
    # 🛡️ P9 (decisione 9) — quanti dati tolti: il conteggio si salva, i valori mai
    if getattr(client, "pii_guard", False) and getattr(client, "last_removed", None) is not None:
        extra["pii_removed"] = int(client.last_removed)
    # 🧭 P7, decisione 6: Annona in sola lettura non vede gli invii fuori casa
    if (HYBRID is not None and HYBRID.annona.enabled and HYBRID.annona.mode == "read"
            and destination["outside"]):
        extra["annona_recorded"] = False
    return extra


def _remember_egress(text: str) -> None:
    """
    🛡️ P9 — «cosa ha visto il modello» per l'ultima risposta: SOLO nella
    sessione corrente (scelta dell'Hub), mai nella conversazione salvata.
    """
    if not text:
        return
    idx = len(st.session_state.get("messages", [])) - 1
    st.session_state.setdefault("egress_views", {})[idx] = text


def _on_pii_anonymized(n_removed: int) -> None:
    """Metadati della conversazione: guard usato e quanti dati tolti (mai i valori)."""
    st.session_state["pii_guard"] = True
    st.session_state["pii_removed"] = st.session_state.get("pii_removed", 0) + int(n_removed or 0)

# ============================================================================
# RAG
# ============================================================================

from rag import KnowledgeBaseManager
from rag.embeddings import embedding_unavailable  # v1.16.1

# ============================================================================
# EXPORT
# ============================================================================

from export import (
    get_messages_for_export,
    export_to_markdown,
    export_to_json,
    export_to_txt,
)

# ============================================================================
# UI
# ============================================================================

from ui import (
    MAIN_CSS,
    render_chat_message,
    render_llm_config,
    render_knowledge_base_config,
    render_conversations_manager,
    render_export_section,
    render_export_preview,
    show_typing_indicator,
    inject_scroll_to_bottom,
)
from ui.sidebar.kb_panel import render_kb_panel
from ui.sidebar.knowledge_base import conversation_kb_fields  # v1.17.0
from rag.index_info import banner_text as kb_banner_text  # v1.16.3
from ui.sidebar.annona_panel import render_annona_panel  # v1.16.0 P7
from core import annona_bridge  # v1.16.0 P8
from ui.sidebar import render_socratic_mode_settings

# 🆕 v1.5.0 - File upload widget
from ui.file_upload import (
    render_file_upload_widget,
    enrich_prompt_with_files,
    images_verdict,
    store_pending_files,
    get_pending_files,
    clear_pending_files,
)

# 🆕 v1.5.0 - Privacy warning dialog
from ui.conversation_reset import reset_conversation  # v1.16.1: una funzione sola
from ui.privacy_warning import (
    check_privacy_risk,
    render_privacy_dialog,
    handle_privacy_action,
    render_privacy_warning_banner,
    reset_privacy_flags,
    should_show_privacy_dialog,
)

# 🆕 v1.6.1 - Socratic module
# 🆕 v1.9.0 - Aggiunto render_socratic_history_sidebar, SocraticHistory
from ui.socratic import clear_socratic_cache, render_socratic_history_sidebar, SocraticHistory

# 🆕 v1.10.0 - Session Map (F2)
from ui.socratic import SessionMapAnalyzer, get_nudge_text
from ui.sidebar.session_map_widget import (
    render_session_map_settings,
    render_session_map_display,
    render_nudge_sidebar,
    render_generate_map_button,
)

# v1.11.1 - Matrix Theme
from ui.style import inject_matrix_style

# ============================================================================
# PAGE CONFIG
# ============================================================================

st.set_page_config(
    page_title=APP_TITLE,
    page_icon=APP_ICON,
    layout="wide",
    initial_sidebar_state="expanded"
)

# v1.11.1 - Matrix Theme
inject_matrix_style()

# Inject CSS
st.markdown(MAIN_CSS, unsafe_allow_html=True)

# ============================================================================
# SESSION STATE INITIALIZATION
# ============================================================================

def initialize_session_state():
    """Inizializza tutte le variabili di sessione necessarie."""
    defaults = {
        "messages": [],
        "conversation_id": generate_conversation_id(),
        "conversation_created_at": datetime.now().isoformat(),
        "total_tokens_estimate": 0,
        "auto_save_enabled": True,
        "kb_manager": KnowledgeBaseManager(),
        "use_knowledge_base": False,
        "connection_type": "Local (Ollama)",
        "current_model": "",
        "models_local": [],
        "show_export_preview": False,
        # KB settings
        "kb_folder_path": "",
        "kb_extensions": [".md", ".txt"],
        "kb_recursive": True,
        "kb_chunk_size": DEFAULT_CHUNK_SIZE,
        "kb_chunk_overlap": DEFAULT_CHUNK_OVERLAP,
        "rag_top_k": DEFAULT_TOP_K_RESULTS,
        # 🆕 v1.5.0 - File upload
        "pending_files": [],
        "pending_has_images": False,
        "pending_warning": None,
        # v1.5.0 - Privacy tracking
        "documents_uploaded_this_session": False,
        "uploaded_files_history": [],
        "privacy_acknowledged_for_cloud": False,
        "show_privacy_dialog": False,
        # v1.14.0 - KB Metadata (chat come Knowledge Base epistemica)
        "kb_metadata": dict(KB_METADATA_DEFAULT),
        "use_chat_kb": False,
        "chat_kb_tipo_filter": [],
        # v1.8.0 - Socratic mode
        "socratic_mode": DEFAULT_SOCRATIC_MODE,
        # v1.10.0 - Session Map (F2)
        "session_map_mode": DEFAULT_SESSION_MAP_MODE,
        "session_map_data": None,
        "n_domande_sessione": 0,
        "nudge_mostrato": False,
    }
    
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

initialize_session_state()

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def add_message(
    role: str, 
    content: str, 
    model: str = None, 
    sources: list = None,
    attachments: list = None,  # 🆕 v1.5.0
    provider: str = None,  # v1.15.4
    extra: dict = None,  # v1.16.0 — metadati del guard / di Annona (mai valori)
):
    """
    Aggiunge un messaggio alla conversazione e salva.
    
    Args:
        role: "user" o "assistant"
        content: Contenuto del messaggio
        model: Nome modello (per assistant)
        sources: Fonti RAG (opzionale)
        attachments: Nomi file allegati (opzionale) 🆕
    """
    message = create_message(role, content, model, sources, provider=provider)
    
    # 🆕 v1.5.0 - Aggiungi attachments se presenti
    if attachments:
        message["attachments"] = attachments
    if extra:
        message.update(extra)
    
    st.session_state["messages"].append(message)
    st.session_state["total_tokens_estimate"] += estimate_tokens(content)
    
    if st.session_state.get("auto_save_enabled", True):
        _save_current_conversation()

def _save_current_conversation():
    """Salva la conversazione corrente su disco."""
    # v1.15.4: in testata chi ha risposto per ultimo, non la sidebar di adesso
    answered = conversation_models(
        st.session_state["messages"],
        st.session_state.get("current_model", ""),
        st.session_state.get("connection_type", ""),
    )
    save_conversation(
        conversation_id=st.session_state["conversation_id"],
        created_at=st.session_state["conversation_created_at"],
        messages=st.session_state["messages"],
        model=answered["model"],
        provider=answered["provider"],
        models_used=answered["models_used"],
        tokens_estimate=st.session_state.get("total_tokens_estimate", 0),
        kb_settings={
            "use_knowledge_base": st.session_state.get("use_knowledge_base", False),
            # v1.17.0 — la cartella e la raccolta dell'indice in uso
            **conversation_kb_fields(),
            "kb_extensions": st.session_state.get("kb_extensions", []),
            "kb_recursive": st.session_state.get("kb_recursive", True),
            "kb_chunk_size": st.session_state.get("kb_chunk_size", DEFAULT_CHUNK_SIZE),
            "kb_chunk_overlap": st.session_state.get("kb_chunk_overlap", DEFAULT_CHUNK_OVERLAP),
            "rag_top_k": st.session_state.get("rag_top_k", DEFAULT_TOP_K_RESULTS),
        },
        socratic_history=SocraticHistory.to_serializable(),  # v1.9.0
        kb_metadata=st.session_state.get("kb_metadata"),  # v1.14.0
        vault_used=st.session_state.get("vault_used", False),  # v1.14.2
        pii_guard=st.session_state.get("pii_guard"),  # v1.16.0
        pii_removed=st.session_state.get("pii_removed", 0),  # v1.16.0
    )

# ============================================================================
# 🆕 v1.6.1 - SOCRATIC CLIENT HELPER
# ============================================================================

def _reasoning_effort(connection_type):
    """🧠 v1.16.2 — reasoning_effort per Local e Remote host, None per il cloud."""
    return reasoning_effort_for(connection_type, st.session_state.get("reasoning_level"))


def get_socratic_client(connection_type, provider, api_key, model, base_url, temperature):
    """
    Crea un client LLM per i bottoni socratici.
    Ritorna None se non è possibile crearlo.
    """
    if not model:
        return None
    
    try:
        return create_client(
            connection_type,
            provider,
            api_key,
            model,
            "Sei un assistente che genera prospettive alternative e stimola la riflessione critica.",
            base_url,
            temperature,
            hybrid=HYBRID,  # v1.16.0 P6
            hybrid_error=HYBRID_ERROR,  # v1.16.1: illeggibile → fuori casa non parte niente
            on_anonymized=_on_pii_anonymized,
            pii_memory=_pii_memory(),  # giro 7b
            reasoning_effort=_reasoning_effort(connection_type),  # v1.16.2
        )
    except Exception:
        return None


def _analyze_session_map(invoke_fn):
    """v1.16.0 giro 5b — la mappa della sessione; se non può partire verso fuori
    casa (guard o gateway senza rizzo-pii) lo dice nella sidebar, senza toccare
    la chat."""
    try:
        return SessionMapAnalyzer.analyze(
            st.session_state["messages"], invoke_fn, st.session_state["conversation_id"]
        )
    except PIIGuardBlocked as exc:
        st.session_state["_side_call_notice"] = str(exc)
        return None

# ============================================================================
# SIDEBAR — v1.12.0 Architettura Sidebar
# ============================================================================

# 1. ⚙️ Configurazione (chiusa di default)
config_expander = st.sidebar.expander("⚙️ Configurazione", expanded=False)
(
    connection_type,
    provider,
    api_key,
    model,
    base_url,
    system_prompt,
    temperature,
    max_messages,
) = render_llm_config(container=config_expander)

# 🔒 v1.16.0 P2 — dove va davvero il testo (calcolato dalla sidebar LLM)
destination = st.session_state.get("egress_destination") or classify_destination(
    connection_type, provider, base_url
)

# 1b. 📚 Knowledge Base — Wiki / Vault (aperta di default per renderla visibile)
kb_expander = st.sidebar.expander("📚 Knowledge Base (Wiki / Vault)", expanded=True)
render_knowledge_base_config(connection_type, base_url=base_url, container=kb_expander)

# 2. 💬 Conversazione (aperta)
render_conversations_manager()

# --------------------------------------------------------------------------
# 2b–2e. KB Chat — ordine logico: flagga → aggiorna → gestisci → usa
# --------------------------------------------------------------------------

# 2b. 📚 Includi nella KB (azione sulla chat corrente)
with st.sidebar.expander("📚 Includi nella Knowledge Base", expanded=False):
    st.caption("Flagga questa conversazione per includerla nella KB alla prossima indicizzazione")

    _kb_meta = st.session_state.get("kb_metadata", dict(KB_METADATA_DEFAULT))

    _includi = st.checkbox(
        "Includi questa chat nella Knowledge Base",
        value=_kb_meta.get("includi_in_kb", False),
        key="kb_meta_includi",
    )

    _rilevanza_map = {"Bassa": 1, "Media": 2, "Alta": 3}
    _rilevanza_label = st.radio(
        "Rilevanza",
        list(_rilevanza_map.keys()),
        index=_kb_meta.get("rilevanza", 1) - 1,
        horizontal=True,
        key="kb_meta_rilevanza",
        disabled=not _includi,
    )

    _tipo_opzioni = ["decisione", "insight", "memoria_aziendale", "riferimento", "sperimentale"]
    _tipo = st.multiselect(
        "Tipo",
        _tipo_opzioni,
        default=[t for t in _kb_meta.get("tipo", []) if t in _tipo_opzioni],
        key="kb_meta_tipo",
        disabled=not _includi,
    )

    _note = st.text_input(
        "Note",
        value=_kb_meta.get("note", ""),
        key="kb_meta_note",
        disabled=not _includi,
    )

    st.session_state["kb_metadata"] = {
        "includi_in_kb": _includi,
        "rilevanza": _rilevanza_map.get(_rilevanza_label, 1),
        "tipo": _tipo if _includi else [],
        "note": _note if _includi else "",
    }

# 2c. 🔄 Aggiorna KB Chat (indicizza le flaggate)
# Avviso se la chat corrente è flaggata in session_state ma non ancora su disco
if st.session_state.get("kb_metadata", {}).get("includi_in_kb"):
    from core import load_conversation as _load_conv, get_kb_metadata as _get_kb_meta
    _disk_data = _load_conv(st.session_state.get("conversation_id", ""))
    _disk_flagged = _get_kb_meta(_disk_data).get("includi_in_kb") if _disk_data else False
    if not _disk_flagged:
        st.sidebar.warning(
            "⚠️ Hai flaggato questa chat per la KB ma non è ancora salvata su disco. "
            "Invia un messaggio (o attendi l'auto-save) prima di aggiornare."
        )

if st.sidebar.button("🔄 Aggiorna KB Chat", key="reindex_chat_kb"):
    _progress_bar = st.sidebar.progress(0, text="Avvio indicizzazione...")

    def _reindex_cb(status: str, frac: float):
        _progress_bar.progress(frac, text=status)

    _reindex_result = reindex_all_chat_kb(progress_callback=_reindex_cb)
    _progress_bar.empty()
    _orphans = _reindex_result.get("orphans_removed", 0)
    if _reindex_result.get("embedding_unavailable"):
        # v1.16.1 — senza il modello la KB Chat non si tocca
        st.sidebar.error(_reindex_result["embedding_unavailable"])
    else:
        st.sidebar.success(
            f"✅ Indicizzate {_reindex_result['chats_indexed']} chat, "
            f"{_reindex_result['total_chunks']} chunk totali"
            + (f" · 🧹 tolte {_orphans} chat non più incluse" if _orphans else "")
        )

st.sidebar.caption("Indicizza tutte le chat flaggate e toglie quelle eliminate o non più incluse — fallo dopo aver salvato nuove chat")

# Stats rapide
_kb_stats = get_kb_chat_stats()
if _kb_stats.get("using_chromadb") and _kb_stats["total_chunks"] > 0:
    st.sidebar.caption(
        f"📊 {_kb_stats['total_chats']} chat · {_kb_stats['total_chunks']} chunk indicizzati"
    )

# 2d. 📚 Gestione KB (modifica/rimozione + bulk-flag)
render_kb_panel()

# 🧭 v1.16.0 P7 — Annona (solo con hybrid.annona.enabled)
render_annona_panel(HYBRID)

# 2e. ✅ Usa KB Chat (toggle retrieval)
_use_chat_kb = st.sidebar.checkbox(
    "📚 Usa KB Chat",
    value=st.session_state.get("use_chat_kb", False),
    help="Includi le chat flaggate nel retrieval RAG",
)
st.session_state["use_chat_kb"] = _use_chat_kb
st.sidebar.caption("Attiva per includere le chat indicizzate nelle risposte")

if _use_chat_kb:
    _tipo_opzioni_filter = ["decisione", "insight", "memoria_aziendale", "riferimento", "sperimentale"]
    _tipo_filter = st.sidebar.multiselect(
        "Filtra per tipo",
        _tipo_opzioni_filter,
        default=st.session_state.get("chat_kb_tipo_filter", []),
        key="chat_kb_tipo_filter_widget",
        help="Vuoto = tutti i tipi",
    )
    st.session_state["chat_kb_tipo_filter"] = _tipo_filter

# 3. 🗺️ Mappa Sessione (aperta)
session_map_mode = render_session_map_settings()
st.session_state["session_map_mode"] = session_map_mode

# Nudge mappa sessione (modalità threshold) — dentro la sezione
if (
    session_map_mode == "threshold"
    and st.session_state.get("nudge_mostrato", False)
    and st.session_state.get("session_map_data") is None
):
    nudge_text = get_nudge_text(st.session_state["n_domande_sessione"])
    if render_nudge_sidebar(nudge_text):
        socratic_client_nudge = get_socratic_client(
            connection_type, provider, api_key, model, base_url, temperature
        )
        if socratic_client_nudge is not None:
            with st.sidebar.spinner("📊 Costruendo mappa sessione..."):
                session_map = _analyze_session_map(socratic_client_nudge.invoke)
                if session_map is not None:
                    st.session_state["session_map_data"] = session_map
                    st.rerun()

# Bottone genera mappa su conversazione caricata (nessuna mappa, messaggi presenti, mode != off)
if (
    st.session_state.get("session_map_data") is None
    and len(st.session_state.get("messages", [])) > 0
    and session_map_mode != "off"
):
    if render_generate_map_button():
        socratic_client_gen = get_socratic_client(
            connection_type, provider, api_key, model, base_url, temperature
        )
        if socratic_client_gen is not None:
            with st.sidebar.spinner("📊 Generando mappa sessione..."):
                session_map = _analyze_session_map(socratic_client_gen.invoke)
                if session_map is not None:
                    st.session_state["session_map_data"] = session_map
                    st.rerun()

# Display mappa se già calcolata + bottone rigenera
if st.session_state.get("session_map_data") is not None:
    rigenera = render_session_map_display(
        st.session_state["session_map_data"],
        model_name=st.session_state.get("current_model", ""),
    )
    if rigenera:
        socratic_client_regen = get_socratic_client(
            connection_type, provider, api_key, model, base_url, temperature
        )
        if socratic_client_regen is not None:
            with st.sidebar.spinner("📊 Rigenerando mappa sessione..."):
                session_map = _analyze_session_map(socratic_client_regen.invoke)
                if session_map is not None:
                    st.session_state["session_map_data"] = session_map
                    st.rerun()

# v1.16.0 giro 5b — una mappa che non è potuta partire lo dice qui
_side_notice = st.session_state.pop("_side_call_notice", None)
if _side_notice:
    st.sidebar.error(_side_notice)

# 4. 🧠 Modalità Socratica (aperta)
socratic_mode = render_socratic_mode_settings()
render_socratic_history_sidebar(socratic_mode)

# 5. 📤 Export (aperta)
render_export_section()

# ============================================================================
# 🆕 v1.5.0 - PRIVACY DIALOG (se necessario)
# ============================================================================

if st.session_state.get("show_privacy_dialog", False):
    st.title("🔐 Conferma Privacy Richiesta")
    
    can_proceed, action = render_privacy_dialog(
        pii_active=st.session_state.get("hybrid_pii_active", False)  # v1.16.0
    )
    
    if can_proceed and action:
        handle_privacy_action(action)
    
    # Blocca il resto dell'interfaccia mentre il dialog è attivo
    st.stop()

# ============================================================================
# MAIN - TITLE AND INFO
# ============================================================================

# 🔒 v1.16.0 — il titolo dice anche dove va il testo (destinazione reale)
_dest_mark = " ☁️" if destination["outside"] else ""
if connection_type == "Cloud provider":
    st.title(f"{APP_ICON} {APP_TITLE} → {provider}{_dest_mark} `{VERSION}`")
elif connection_type == "Remote host":
    _remote = "Remote esterno" if destination["outside"] else "Remote"
    st.title(f"{APP_ICON} {APP_TITLE} → {_remote}{_dest_mark} `{VERSION}`")
else:
    st.title(f"{APP_ICON} {APP_TITLE} → Ollama{_dest_mark} `{VERSION}`")

# ============================================================================
# 🆕 v1.5.0 - PRIVACY WARNING BANNER (se su Cloud con documenti)
# ============================================================================

render_privacy_warning_banner()

# 🧭 v1.16.0 P8 — il gateway sperimentale si dichiara, con quello che si perde
_use_gateway = bool(
    HYBRID is not None and HYBRID.annona.enabled and HYBRID.annona.mode == "gateway"
    and destination["outside"]
)
if _use_gateway:
    st.warning(
        "🧭 **Gateway Annona — SPERIMENTALE.** Verso fuori casa decide, redige, chiama il "
        "modello e registra Annona. Si perde: " + "; ".join(annona_bridge.GATEWAY_LOSSES) + "."
    )


# ============================================================================
# KNOWLEDGE BASE BANNER
# ============================================================================

# 🧮 v1.16.1 — il modello degli embedding non si carica: le KB non si usano e
# non si toccano, la chat prosegue senza (e lo dice)
_embedding_error = (
    embedding_unavailable()
    if (st.session_state.get("use_knowledge_base") or st.session_state.get("use_chat_kb"))
    else None
)
if _embedding_error:
    st.warning(_embedding_error)

if st.session_state.get("use_knowledge_base") and _embedding_error:
    pass  # già detto sopra
elif st.session_state.get("use_knowledge_base"):
    kb_manager: KnowledgeBaseManager = st.session_state.get("kb_manager")
    if kb_manager and kb_manager.is_indexed():
        stats = kb_manager.get_stats()
        if stats.get("stale"):
            # v1.17.0 — fatto con un altro modello degli embedding: non si
            # azzera più in silenzio, e finché non si rifà non si interroga
            st.warning(
                f"📚 Knowledge Base attivata, ma l'indice in uso è da rifare · "
                f"{kb_banner_text(stats)}. Rifallo dalla barra laterale, o scegline un altro."
            )
        else:
            # v1.16.3 — che cosa c'è nell'indice in uso: sorgente, documenti e
            # chunk, data e parametri (il percorso intero è nella barra laterale)
            st.success(f"📚 **Knowledge Base ATTIVA** · {kb_banner_text(stats)}")
    else:
        st.warning("📚 Knowledge Base attivata ma non indicizzata. Indicizza una sorgente nella sidebar.")
else:
    if NEWS_BANNER_ENABLED:
        st.info(f"✨ **Novità {NEWS_BANNER_VERSION}**: {NEWS_BANNER_TEXT}")

# ============================================================================
# CONNECTION INDICATOR
# ============================================================================

# 🔒 H3b — il banner riflette la destinazione reale (classify_url),
# non l'etichetta della modalità
if connection_type in ("Local (Ollama)", "Remote host"):
    url_info = classify_url(base_url)
    cat = url_info["category"]
    host = url_info["hostname"]
    if cat in ("loopback", "private"):
        st.success(f"🔒 **Rete fidata** - i dati restano nella tua rete ({host})")
    elif cat == "public":
        st.warning(f"⚠️ **Host esterno** - i dati escono dalla tua rete verso {host}")
    elif cat == "link_local":
        st.error("🔒 **Connessione bloccata** - endpoint metadati cloud")
    else:  # invalid
        st.info("ℹ️ **URL non valido o non risolvibile** - verifica l'indirizzo")
elif destination["outside"]:
    st.warning("☁️ **Cloud** - Dati esterni (KB e Upload disabilitati)")
else:
    # v1.16.0 P2 — cloud «Custom» su localhost/LAN (es. LM Studio): in casa
    st.success(f"🔒 **Rete fidata** - endpoint «Custom» nella tua rete ({destination['host']})")

# ============================================================================
# STATS
# ============================================================================

messages = st.session_state.get("messages", [])
c1, c2, c3, c4 = st.columns(4)
c1.metric("📝 Messaggi", len(messages))
c2.metric("👤 Domande", len([m for m in messages if m["role"] == "user"]))
c3.metric("🪙 Token", f"{st.session_state.get('total_tokens_estimate', 0):,}")
c4.metric("🆔 ID", st.session_state.get("conversation_id", "N/A")[-8:])

# ============================================================================
# EXPORT PREVIEW (if requested)
# ============================================================================

if st.session_state.get("show_export_preview"):
    render_export_preview()

st.markdown("---")

# ============================================================================
# CHAT AREA - 🆕 v1.6.1 con supporto client socratico
# ============================================================================

st.subheader("💬 Conversazione")

# 🆕 v1.6.1 - Prepara client per bottoni socratici
socratic_client = get_socratic_client(
    connection_type, provider, api_key, model, base_url, temperature
)

if not messages:
    if st.session_state.get("use_knowledge_base"):
        st.info("👋 Knowledge Base attiva! Fai una domanda sui tuoi documenti.")
    else:
        st.info("👋 Inizia una conversazione!")
else:
    # v1.8.0 - Passa messages_list e socratic_mode a render_chat_message
    for idx, msg in enumerate(messages):
        render_chat_message(
            msg,
            idx,
            socratic_client,
            messages_list=messages,
            socratic_mode=socratic_mode
        )

# v1.9.0 - Auto-save dopo esplorazione socratica
if st.session_state.pop("_socratic_save_needed", False):
    _save_current_conversation()

st.markdown("---")

# ============================================================================
# INPUT AREA - v1.5.0 con File Upload
# ============================================================================

st.subheader("✍️ Messaggio")

# 🆕 v1.5.0 - FILE UPLOAD WIDGET (FUORI dal form!)
# Nota: st.file_uploader non funziona correttamente dentro st.form
processed_files, has_images, upload_warning = render_file_upload_widget(
    connection_type=connection_type,
    current_model=model,
    key="chat_file_upload",
    outside=destination["outside"],  # v1.16.0 P2
    base_url=base_url,  # v1.21.0 — le immagini: lo dice il server
    api_key=api_key,
)

# Salva file in session_state per uso nel submit
store_pending_files(processed_files, has_images, upload_warning)

# Riepilogo file se presenti
if processed_files:
    valid_count = len([f for f in processed_files if not f.error])
    if valid_count > 0:
        st.success(f"📎 {valid_count} file pronti per l'invio")

# 🛡️ v1.16.0 P6 — messaggio bloccato dal guard: l'avviso resta, il testo torna nella casella
_guard_notice = st.session_state.pop("_guard_blocked_notice", None)
if _guard_notice:
    st.error(_guard_notice)

# ========== FORM MESSAGGIO ==========
# v1.16.0 (giro 6) — un testo non inviato torna nella casella e ci resta: la
# casella ha una chiave, quindi il valore sopravvive ai rerun (anche a quelli
# della sidebar) finché l'utente non invia di nuovo o non la svuota lui.
if "_restore_input" in st.session_state:
    st.session_state["msg_input"] = st.session_state.pop("_restore_input")

# v1.16.0 giro 7c — niente clear_on_submit: lo svuotamento lo fa il browser, che
# al rerun successivo (es. la temperatura nella sidebar) rimanda alla casella il
# suo valore vuoto e copre il testo rimesso dal server. La casella la svuota il
# server dopo un invio partito (_restore_input = "" più sotto).
with st.form("msg_form", clear_on_submit=False):
    placeholder = (
        "Chiedi qualcosa sui tuoi documenti..." 
        if st.session_state.get("use_knowledge_base") 
        else "Scrivi il tuo messaggio..."
    )
    user_input = st.text_area(
        "Messaggio",
        key="msg_input",  # v1.16.0 giro 6: il testo rimesso resta nella casella
        height=100, 
        placeholder=placeholder, 
        label_visibility="collapsed"
    )
    
    col1, col2, _ = st.columns([2, 2, 6])
    with col1:
        submit = st.form_submit_button(
            "🚀 Invia", 
            use_container_width=True, 
            type="primary"
        )

# Reset button (fuori dal form)
_, col_reset, _ = st.columns([2, 2, 6])
with col_reset:
    if st.button("🔄 Nuova", use_container_width=True):
        reset_conversation()
        st.rerun()

# ============================================================================
# MESSAGE SUBMISSION WITH RAG + FILE ATTACHMENTS (v1.5.0)
# ============================================================================

if submit and user_input.strip():
    # H1c: base_url è usato solo per Local/Remote e Cloud "Custom" —
    # per i provider cloud fissi il check non si applica
    _uses_base_url = (
        connection_type != "Cloud provider"
        or provider not in ("OpenAI", "Anthropic (Claude)", "Google Gemini")
    )
    _url_blocked, _url_block_reason = is_blocked(base_url) if _uses_base_url else (False, "")

    _pre_block = None  # v1.16.0 giro 6 — blocco prima dell'invio: il testo torna nella casella
    if not model and connection_type == "Remote host":
        # v1.20.0 — il campo «Modello» di Remote host parte vuoto
        _pre_block = "❌ Scegli un modello: premi «🔄 Aggiorna modelli» o scrivi il nome."
    elif not model:
        _pre_block = "❌ Seleziona un modello!"
    elif connection_type == "Cloud provider" and not api_key:
        _pre_block = "❌ Inserisci API key!"
    elif destination["outside"] and (st.session_state.get("use_knowledge_base") or st.session_state.get("use_chat_kb")):
        # 🔒 v1.16.0 P2 — destinazione reale, non l'etichetta
        _pre_block = f"🔒 {outside_label(destination)} bloccato con Knowledge Base o KB Chat attiva!"
    elif _url_blocked:
        _pre_block = f"🔒 Connessione bloccata per sicurezza: {_url_block_reason}"
    elif HYBRID_ERROR and destination["outside"]:
        # v1.16.0 — configurazione ibrida illeggibile: non si sa se rizzo-pii
        # doveva essere acceso, quindi verso fuori casa non parte niente
        _pre_block = hybrid_error_message(HYBRID_ERROR)

    if _pre_block:
        st.session_state["_restore_input"] = user_input
        st.session_state["_guard_blocked_notice"] = _pre_block
        st.rerun()
    else:
        # v1.16.0 giro 6 — partito l'invio, la casella si svuota (anche fuori dal
        # browser); i blocchi qui sotto rimettono il testo con _restore_input
        st.session_state["_restore_input"] = ""
        _sent_index = None        # v1.16.0 — la domanda di questo invio
        _stream_started = False   # v1.16.0 — la richiesta è partita?
        try:
            # 🆕 v1.5.0 - Recupera file da session_state
            pending_files, pending_has_images, _ = get_pending_files()
            
            # Lista nomi file per metadati messaggio
            attachment_names = get_attachment_names(pending_files) if pending_files else None
            
            # 🆕 Arricchisci prompt con contenuto file
            # v1.21.0 — se il modello accetta le immagini lo dice il server
            # (la risposta è già ricordata dal widget); fuori casa mai (ADR-0001)
            can_use_images = (
                pending_has_images
                and not destination["outside"]
                and images_verdict(connection_type, model, base_url, api_key)[0]
            )
            enriched_input, images_data = enrich_prompt_with_files(
                user_input.strip(),
                pending_files,
                include_images=can_use_images
            )
            
            # Add user message (mostra testo originale, non enriched)
            add_message("user", user_input.strip(), attachments=attachment_names)
            _sent_index = len(st.session_state["messages"]) - 1

            # 🆕 v1.10.0 - Incrementa contatore domande sessione
            st.session_state["n_domande_sessione"] += 1

            # 🆕 v1.14.2 - Marca vault_used se vault attivo (una volta True, resta True)
            if (st.session_state.get(VAULT_SESSION_KEY)
                    and st.session_state.get(VAULT_LAST_SYNC_KEY, 0)):
                st.session_state["vault_used"] = True

            # Prepare RAG context if active
            context_text = ""
            sources = []
            
            if st.session_state.get("use_knowledge_base"):
                kb_manager: KnowledgeBaseManager = st.session_state.get("kb_manager")
                if kb_manager and kb_manager.is_indexed():
                    top_k = st.session_state.get("rag_top_k", DEFAULT_TOP_K_RESULTS)
                    with st.spinner("🔍 Ricerca documenti rilevanti..."):
                        context_text, sources = kb_manager.get_context_for_prompt(
                            user_input.strip(),
                            top_k
                        )

                    if context_text:
                        st.info(f"📎 Trovati {len(sources)} documenti KB")

            # v1.14.0 — Chat KB retrieval (merge con wiki se attivo)
            if st.session_state.get("use_chat_kb"):
                top_k_chat = st.session_state.get("rag_top_k", DEFAULT_TOP_K_RESULTS)
                _tipo_f = st.session_state.get("chat_kb_tipo_filter", []) or None
                with st.spinner("📚 Ricerca nella KB Chat..."):
                    chat_kb_results = search_chat_kb(
                        user_input.strip(), top_k=top_k_chat, tipo_filter=_tipo_f
                    )
                if chat_kb_results:
                    chat_context_parts = []
                    for j, r in enumerate(chat_kb_results, 1):
                        meta = r.get("metadata", {})
                        src = meta.get("chat_titolo", meta.get("chat_id", "chat"))
                        chat_context_parts.append(f"[Chat KB {j}: {src}]\n{r['text']}")
                        src_label = f"💬 {src}"
                        if src_label not in sources:
                            sources.append(src_label)
                    chat_context = "\n\n---\n\n".join(chat_context_parts)
                    if context_text:
                        context_text += "\n\n--- CHAT KB ---\n\n" + chat_context
                    else:
                        context_text = chat_context
                    st.info(f"📚 Trovati {len(chat_kb_results)} risultati dalla KB Chat")
            
            # Create LLM client
            with st.spinner("🔧 Connessione..."):
                client = create_client(
                    connection_type, 
                    provider, 
                    api_key, 
                    model, 
                    system_prompt, 
                    base_url, 
                    temperature,
                    hybrid=HYBRID,  # v1.16.0 P6
                    hybrid_error=HYBRID_ERROR,  # v1.16.1
                    on_anonymized=_on_pii_anonymized,
                    pii_memory=_pii_memory(),  # giro 7b
                    reasoning_effort=_reasoning_effort(connection_type),  # v1.16.2
                )
            
            # Prepare prompt
            history = get_conversation_history(
                st.session_state.get("messages", []),
                max_messages
            )
            
            # Build prompt with RAG context + FILE ATTACHMENTS
            if context_text:
                # System prompt enriched with KB context
                rag_system = f"""{system_prompt}

IMPORTANTE: Usa le seguenti informazioni dalla Knowledge Base per rispondere. 
Se la risposta non è presente nei documenti, dillo chiaramente.
Cita sempre le fonti quando usi informazioni dai documenti.

--- DOCUMENTI RILEVANTI (KB) ---
{context_text}
--- FINE DOCUMENTI KB ---"""
                
                # Usa enriched_input che include anche i file allegati
                full_prompt = f"{rag_system}\n\nUtente: {enriched_input}\n\nAssistente:"
            else:
                # Normal prompt with history + file attachments
                context = ""
                for msg in history[:-1]:
                    role_label = "Utente" if msg["role"] == "user" else "AI"
                    context += f"{role_label}: {msg['content']}\n\n"
                full_prompt = (
                    f"{context}Utente: {enriched_input}\n\nAI:" 
                    if context 
                    else enriched_input
                )
            
            # Invoke LLM with streaming ✨ v1.6.0 / v1.14.3
            # ✅ ADR-0001 — Vision local-only: con modello vision e immagini allegate
            # l'input diventa [TextBlock, MediaBlock...]; immagini effimere, mai su cloud.
            llm_input = full_prompt
            if can_use_images and images_data:
                try:
                    media_blocks = build_media_blocks(images_data)
                    if media_blocks:
                        llm_input = [TextBlock(content=full_prompt), *media_blocks]
                except Exception as vision_err:
                    logging.warning(
                        "Vision: costruzione MediaBlock fallita (%s), fallback al prompt testuale",
                        vision_err,
                    )

            _gateway_result = None
            if _use_gateway:
                # 🧭 v1.16.0 P8 — Annona esegue il passo: niente streaming
                with st.chat_message("assistant"):
                    st.caption("🧭 Gateway Annona — sperimentale")
                    _gw_prompt = full_prompt if context_text else (
                        f"{system_prompt}\n\n{full_prompt}" if system_prompt else full_prompt
                    )
                    with st.spinner("🧭 Annona sta eseguendo il passo (niente streaming)..."):
                        _gateway_result = annona_bridge.gateway_ask(
                            annona_bridge.make_client(HYBRID.annona), _gw_prompt
                        )
                    response_text = _gateway_result.text
                    st.markdown(response_text)

            # Display streaming response with typing indicator + auto-scroll
            if _gateway_result is None:
                with st.chat_message("assistant"):
                    # v1.14.3 — Typing indicator: pallini animati prima del primo token
                    typing_placeholder = st.empty()
                    # v1.21.0 — per Local e Remote host, dopo 10 secondi, anche la
                    # riga «il server potrebbe stare caricando il modello»
                    with typing_placeholder:
                        show_typing_indicator(connection_type)

                    placeholder = st.empty()
                    response_text = ""
                    previous_text = ""

                    _stream_started = True
                    for chunk in client.stream_invoke(llm_input):
                        # Prima iterazione: rimuovi typing indicator
                        typing_placeholder.empty()

                        current_text = getattr(chunk, "text", str(chunk))
                        if current_text:
                            new_text = current_text[len(previous_text):]
                            if new_text:
                                response_text += new_text
                                previous_text = current_text
                                # v1.14.3 — Cursore ▌ durante lo streaming
                                placeholder.markdown(response_text + "▌")

                    # 🧠 v1.16.2 — risposta vuota (es. ragionamento fino al limite
                    # dei token): la chat non resta muta, la domanda porta il motivo
                    if not response_text.strip():
                        typing_placeholder.empty()
                        placeholder.empty()
                        raise EmptyModelAnswer()

                    # Risposta finale senza cursore
                    placeholder.markdown(response_text)
                    # v1.14.3 — Scroll finale a fondo pagina
                    inject_scroll_to_bottom()

            # Add response with sources to conversation
            if _gateway_result is not None:
                # 🧭 v1.16.0 P8 — chi ha risposto lo ha scelto la policy di Annona
                _gw = _gateway_result.summary
                add_message(
                    "assistant",
                    response_text,
                    model=f"annona:{_gw.get('substrate', '?')}",
                    sources=sources if sources else None,
                    provider="Annona gateway (sperimentale)",
                    extra={"annona_gateway": True, "annona_placement": _gw},
                )
                _remember_egress(_gateway_result.egress_text)
            else:
                add_message(
                    "assistant",
                    response_text,
                    model=model,
                    sources=sources if sources else None,
                    provider=connection_type,  # v1.15.4
                    extra=_answer_extra(client, destination),  # v1.16.0
                )
                if getattr(client, "pii_guard", False):
                    _remember_egress(client.last_egress)
            
            # 🆕 v1.5.0 - Pulisci file pending dopo invio
            clear_pending_files()

            # 🆕 v1.10.0 - Session Map: logica post-risposta
            map_mode = st.session_state.get("session_map_mode", "off")
            n_domande = st.session_state["n_domande_sessione"]

            if map_mode == "progressive" and n_domande >= SESSION_MAP_PROGRESSIVE_VISIBLE_AFTER:
                # Modalità progressiva: aggiorna mappa dopo ogni risposta
                session_map = _analyze_session_map(client.invoke)
                if session_map is not None:
                    st.session_state["session_map_data"] = session_map

            elif map_mode == "threshold" and not st.session_state["nudge_mostrato"]:
                if n_domande >= SESSION_MAP_NUDGE_THRESHOLD:
                    st.session_state["nudge_mostrato"] = True

            st.rerun()

        except PIIGuardBlocked as e:
            # 🛡️ v1.16.0 P6 — verso fuori casa non è partito niente: la domanda
            # non resta in chat come inviata, il testo torna nella casella
            msgs = st.session_state.get("messages", [])
            if msgs and msgs[-1].get("role") == "user":
                _blocked_msg = msgs.pop()
                # v1.16.0 giro 6 — la domanda non è in chat: fuori anche dalla stima dei token
                st.session_state["total_tokens_estimate"] = max(
                    0, st.session_state.get("total_tokens_estimate", 0)
                    - estimate_tokens(_blocked_msg.get("content", ""))
                )
                st.session_state["n_domande_sessione"] = max(
                    0, st.session_state.get("n_domande_sessione", 1) - 1
                )
                if st.session_state.get("auto_save_enabled", True):
                    if msgs:
                        _save_current_conversation()
                    else:
                        # la conversazione era solo questa domanda: niente file vuoto
                        delete_conversation(st.session_state["conversation_id"])
            st.session_state["_restore_input"] = user_input
            st.session_state["_guard_blocked_notice"] = str(e)
            st.rerun()

        except Exception as e:
            # v1.16.0 (decisione 11) — se la domanda di questo invio non ha avuto
            # risposta, l'errore resta accanto a lei (salvato, visibile al rerun)
            msgs = st.session_state.get("messages", [])
            if (_sent_index is not None and _sent_index == len(msgs) - 1
                    and msgs[_sent_index].get("role") == "user"):
                _status = (SEND_EMPTY if isinstance(e, (annona_bridge.AnnonaGatewayEmpty,  # giro 7b
                                                        EmptyModelAnswer))  # v1.16.2
                           else classify_send_error(e, _stream_started))
                mark_send_failed(msgs[_sent_index], _status, e)
                if st.session_state.get("auto_save_enabled", True):
                    _save_current_conversation()
                st.rerun()
            st.error(f"❌ Errore: {e}")

# ============================================================================
# FOOTER
# ============================================================================

st.markdown("---")
c1, c2, _ = st.columns([2, 8, 2])
c1.caption("🤖 DeepAiUG by Gilles")
c2.caption(f"{VERSION} - Socratic Mode | DeepAiUG © 2026")

# Visual indicators — 🔒 v1.16.0: la destinazione reale, non l'etichetta
if destination["outside"]:
    # Rosso fuori casa (cloud o host su internet: dati esterni)
    st.markdown(
        '<style>.stApp { border-top: 4px solid #ff6b6b !important; }</style>',
        unsafe_allow_html=True
    )
else:
    # Verde per Local/Remote (safe: dati locali)
    st.markdown(
        '<style>.stApp { border-top: 4px solid #4CAF50 !important; }</style>',
        unsafe_allow_html=True
    )