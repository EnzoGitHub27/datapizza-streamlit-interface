# config/constants.py
# DeepAiUG v1.5.0 - Costanti globali
# ============================================================================

from pathlib import Path

# ============================================================================
# VERSIONE
# ============================================================================

VERSION = "1.22.0"
VERSION_STRING = f"v{VERSION}"
VERSION_DESCRIPTION = "💾 Sotto il menu «Modello» un riquadro dice che cosa il server ha in memoria, e accanto a ogni modello c'è «Scarica dalla memoria» (Local e Remote host; lo stato si chiede con un pulsante, non è in diretta). Se un'altra voce della stessa macchina ha un modello in memoria, il riquadro lo dice. E se un modello legge le immagini lo sai prima di allegarne una: «🖼️ legge le immagini»."

# ============================================================================
# PATHS
# ============================================================================

# Base directory (parent della cartella config)
BASE_DIR = Path(__file__).parent.parent

# Directory per dati
CONVERSATIONS_DIR = BASE_DIR / "conversations"
KNOWLEDGE_BASE_DIR = BASE_DIR / "knowledge_base"
WIKI_CACHE_DIR = BASE_DIR / "wiki_cache"
SECRETS_DIR = BASE_DIR / "secrets"

# File di configurazione
WIKI_CONFIG_FILE = BASE_DIR / "wiki_sources.yaml"
WIKI_CONFIG_ALT = BASE_DIR / "config" / "wiki_sources.yaml"
REMOTE_SERVERS_CONFIG_FILE = BASE_DIR / "remote_servers.yaml"
REMOTE_SERVERS_CONFIG_ALT = BASE_DIR / "config" / "remote_servers.yaml"
SECURITY_SETTINGS_FILE = BASE_DIR / "security_settings.yaml"
SECURITY_SETTINGS_ALT = BASE_DIR / "config" / "security_settings.yaml"

# ============================================================================
# DEFAULTS - CONVERSAZIONE
# ============================================================================

DEFAULT_MAX_MESSAGES = 50
DEFAULT_MAX_TOKENS_ESTIMATE = 8000

# ============================================================================
# DEFAULTS - RAG
# ============================================================================

# v1.16.3 — l'embedder (multilingual-e5-small) legge al massimo 512 token per
# chunk, circa 1.500-1.800 caratteri in italiano: quello che viene dopo non
# entra nella ricerca. 1200 è il valore più grande che sui vault misurati non
# perde niente; oltre 1600 più di un chunk su venti perde la coda.
DEFAULT_CHUNK_SIZE = 1200  # caratteri
DEFAULT_CHUNK_OVERLAP = 200  # caratteri
DEFAULT_TOP_K_RESULTS = 5  # documenti per query

# v1.16.3 — i limiti dei cursori nella barra laterale
CHUNK_SIZE_MIN = 400
CHUNK_SIZE_MAX = 1600
CHUNK_OVERLAP_MAX = 400
TOP_K_MAX = 15

# v1.15.0 — Modello di embedding multilingua usato da ChromaDB
# Override possibile via env var DEEPAIUG_EMBEDDING_MODEL.
# Vedi rag/embeddings.py per dettagli e modelli alternativi.
import os as _os
DEFAULT_EMBEDDING_MODEL = _os.environ.get(
    "DEEPAIUG_EMBEDDING_MODEL",
    "intfloat/multilingual-e5-small",
)

# ============================================================================
# FORMATI FILE SUPPORTATI
# ============================================================================

SUPPORTED_EXTENSIONS = {
    ".md": "Markdown",
    ".txt": "Testo",
    ".html": "HTML",
    ".htm": "HTML",
    ".pdf": "PDF",
}

# ============================================================================
# EXPORT FORMATS
# ============================================================================

EXPORT_FORMATS = {
    "Markdown": {"ext": ".md", "icon": "📝", "mime": "text/markdown"},
    "JSON": {"ext": ".json", "icon": "📋", "mime": "application/json"},
    "TXT": {"ext": ".txt", "icon": "📄", "mime": "text/plain"},
    "PDF": {"ext": ".pdf", "icon": "📕", "mime": "application/pdf"},
}

CONTENT_OPTIONS = {
    "Conversazione completa": None,
    "Ultimi 10 messaggi": 10,
    "Ultimi 20 messaggi": 20,
    "Ultimi 50 messaggi": 50,
}

# ============================================================================
# UI - COLORI
# ============================================================================

USER_MESSAGE_COLOR = "#E3F2FD"
ASSISTANT_MESSAGE_COLOR = "#F5F5F5"
USER_MESSAGE_COLOR_DARK = "#1E3A5F"
ASSISTANT_MESSAGE_COLOR_DARK = "#2D2D2D"

# ============================================================================
# PROVIDERS CLOUD
# ============================================================================

CLOUD_PROVIDERS = {
    "OpenAI": {
        "key_name": "openai",
        "env_var": "OPENAI_API_KEY",
        "default_model": "gpt-4o-mini",
        "base_url": "https://api.openai.com/v1",
    },
    "Anthropic (Claude)": {
        "key_name": "anthropic",
        "env_var": "ANTHROPIC_API_KEY",
        "default_model": "claude-sonnet-4-20250514",
        "base_url": "https://api.anthropic.com",
    },
    "Google Gemini": {
        "key_name": "google",
        "env_var": "GOOGLE_API_KEY",
        "default_model": "gemini-1.5-pro",
        "base_url": "https://generativelanguage.googleapis.com",
    },
    "Custom": {
        "key_name": "custom",
        "env_var": "CUSTOM_API_KEY",
        "default_model": "",
        "base_url": "",
    },
}

# ============================================================================
# MEDIAWIKI DEFAULTS
# ============================================================================

MEDIAWIKI_DEFAULT_USER_AGENT = f"DeepAiUGBot/{VERSION}"
MEDIAWIKI_DEFAULT_REQUEST_DELAY = 0.5
MEDIAWIKI_DEFAULT_BATCH_SIZE = 50
MEDIAWIKI_DEFAULT_TIMEOUT = 30

# ============================================================================
# WIKI TYPES SUPPORTATI
# ============================================================================

WIKI_TYPES = {
    "mediawiki": {
        "name": "MediaWiki",
        "icon": "🌐",
        "description": "Wikipedia, wiki aziendali (mwclient)",
        "package": "mwclient",
    },
    "dokuwiki": {
        "name": "DokuWiki",
        "icon": "📘",
        "description": "Wiki leggera per documentazione tecnica",
        "package": "dokuwiki",
    },
    "local": {
        "name": "Cartella Locale",
        "icon": "📁",
        "description": "File locali (MD, TXT, HTML, PDF)",
        "package": None,
    },
}

# ============================================================================
# FILE UPLOAD IN CHAT - v1.5.0
# ============================================================================

# Estensioni per st.file_uploader (senza punto)
ALLOWED_UPLOAD_TYPES = ["pdf", "txt", "md", "docx", "png", "jpg", "jpeg", "gif", "webp"]

# Pattern per rilevare modelli Vision (case-insensitive)
VISION_MODEL_PATTERNS = [
    "llava",
    "llava-llama3",
    "llava-phi3",
    "llava-v1.6",
    "granite3-vision",
    "granite3.2-vision",
    "moondream",
    "bakllava",
    "cogvlm",
    "fuyu",
    "minicpm-v",
]

# Limiti upload
MAX_FILE_SIZE_MB = 10
MAX_DOCUMENT_CHARS = 50000

# ============================================================================
# SOCRATIC MODES - v1.8.0
# ============================================================================

SOCRATIC_MODES = {
    "fast": {
        "name": "Veloce",
        "icon": "🚀",
        "description": "Nessun bottone socratico - risposte immediate",
        "show_buttons": False,
        "show_reflection_invite": False,
    },
    "standard": {
        "name": "Standard",
        "icon": "⚖️",
        "description": "Bottoni socratici visibili sotto le risposte",
        "show_buttons": True,
        "show_reflection_invite": False,
    },
    "socratic": {
        "name": "Socratico",
        "icon": "🧠",
        "description": "Bottoni + invito esplicito a riflettere",
        "show_buttons": True,
        "show_reflection_invite": True,
    },
}

DEFAULT_SOCRATIC_MODE = "standard"

# ============================================================================
# SESSION MAP - v1.10.0
# ============================================================================

SESSION_MAP_MODES = {
    "progressive": {
        "name": "Progressiva",
        "icon": "🔄",
        "description": "La mappa si aggiorna dopo ogni risposta, visibile dopo N domande",
    },
    "threshold": {
        "name": "A soglia",
        "icon": "🔔",
        "description": "Nudge dopo N domande — l'utente decide se aprire la mappa",
    },
    "off": {
        "name": "Disattivata",
        "icon": "⏹️",
        "description": "Nessuna mappa, nessun nudge",
    },
}

DEFAULT_SESSION_MAP_MODE = "threshold"
SESSION_MAP_NUDGE_THRESHOLD = 5
SESSION_MAP_PROGRESSIVE_VISIBLE_AFTER = 4

# ============================================================================
# F3 VAULT SUPPORT - v1.13.0
# ============================================================================

VAULT_TYPES = {
    'obsidian': {
        'label':            'Vault Obsidian',
        'icon':             '🟣',
        'include_ext':      ['.md', '.canvas'],
        'exclude_patterns': ['.obsidian', 'templates', '.trash', '.archive']
    },
    'logseq': {
        'label':            'Vault LogSeq',
        'icon':             '🟤',
        'include_ext':      ['.md', '.org'],
        'exclude_patterns': ['logseq/bak', 'logseq/version-files']
    },
    'notion': {
        'label':            'Export Notion',
        'icon':             '⬛',
        'include_ext':      ['.md'],
        'exclude_patterns': []
    },
    'folder': {
        'label':            'Cartella',
        'icon':             '📁',
        'include_ext':      ['.md', '.txt', '.pdf', '.docx'],
        'exclude_patterns': []
    }
}

VAULT_SESSION_KEY    = 'active_vault'
VAULT_LAST_SYNC_KEY  = 'vault_last_sync'
VAULT_FILE_COUNT_KEY = 'vault_file_count'
