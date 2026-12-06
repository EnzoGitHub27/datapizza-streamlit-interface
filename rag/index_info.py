# rag/index_info.py
# DeepAiUG v1.16.3 - Che cosa c'è nell'indice della Knowledge Base
# ============================================================================
# A ogni indicizzazione riuscita si registra, nei metadati della raccolta di
# ChromaDB, di che cosa è fatto l'indice: sorgente, tipo, documenti, chunk,
# dimensione e sovrapposizione dei chunk, data, chunk oltre il limite
# dell'embedder, secondi impiegati. I dati stanno nella raccolta e non in un
# file accanto: se la raccolta si svuota o si ricrea (nuova indicizzazione,
# cambio del modello degli embedding) spariscono con lei, e non possono
# restare vecchi.
#
# Qui ci sono solo funzioni senza Streamlit e senza ChromaDB: i nomi dei
# campi, il confronto fra sorgenti e i testi mostrati nel banner e nella
# barra laterale.
# ============================================================================

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

# Prefisso delle chiavi nei metadati della raccolta
META_PREFIX = "index_"

# I campi registrati (senza prefisso)
FIELDS = (
    "source",         # percorso della cartella, o indirizzo della wiki
    "source_type",    # local | mediawiki | dokuwiki
    "documents",      # numero dei documenti
    "chunks",         # numero dei chunk
    "chunk_size",     # dimensione del chunk (caratteri)
    "chunk_overlap",  # sovrapposizione (caratteri)
    "at",             # data e ora, formato ISO
    "over_limit",     # chunk oltre la lunghezza massima dell'embedder
    "token_limit",    # la lunghezza massima, letta dal modello
    "seconds",        # secondi per embedding e scrittura
)

NOT_RECORDED = "non registrato"

# Secondi a chunk per multilingual-e5-small sulla CPU (misura dell'Hub,
# 06/12/2026, i7 del portatile). Gli altri modelli in proporzione alla
# tabella dei secondi a file di rag/embeddings.py.
DEFAULT_SECONDS_PER_CHUNK = 0.15
# Oltre questa lunghezza l'embedder smette di leggere (512 token sono circa
# 1.500-1.800 caratteri in italiano): un chunk più lungo non costa di più.
_CHARS_AT_TOKEN_LIMIT = 1600


def to_metadata(info: Dict[str, Any]) -> Dict[str, Any]:
    """I campi dell'indice come chiavi dei metadati di ChromaDB (niente None)."""
    return {
        META_PREFIX + k: info[k]
        for k in FIELDS
        if info.get(k) is not None
    }


def from_metadata(metadata: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """I campi dell'indice letti dai metadati della raccolta."""
    metadata = metadata or {}
    return {
        k: metadata[META_PREFIX + k]
        for k in FIELDS
        if metadata.get(META_PREFIX + k) is not None
    }


def normalize_source(source_type: Optional[str], source: Optional[str]) -> str:
    """Una forma sola per la stessa sorgente: percorso risolto, o indirizzo senza «/» finale."""
    if not source:
        return ""
    source = str(source).strip()
    if (source_type or "local") == "local":
        try:
            return str(Path(source).expanduser().resolve())
        except (OSError, RuntimeError):
            return source
    return source.rstrip("/")


def describe_adapter(adapter) -> Tuple[str, str]:
    """(tipo, sorgente) dell'adapter: la cartella locale o l'indirizzo della wiki."""
    folder = getattr(adapter, "folder_path", None)
    if folder:
        return "local", normalize_source("local", folder)
    kind = type(adapter).__name__.lower()
    if "mediawiki" in kind:
        source_type = "mediawiki"
    elif "dokuwiki" in kind:
        source_type = "dokuwiki"
    else:
        source_type = str(getattr(adapter, "name", "sorgente")).lower()
    url = getattr(adapter, "wiki_url", "") or (getattr(adapter, "config", None) or {}).get("url", "")
    return source_type, normalize_source(source_type, url)


def is_recorded(info: Optional[Dict[str, Any]]) -> bool:
    """False per un indice costruito prima della 1.16.3 (senza sorgente registrata)."""
    return bool(info and info.get("source"))


def source_name(info: Optional[Dict[str, Any]]) -> str:
    """Il nome breve della sorgente: la cartella, o l'host della wiki."""
    if not is_recorded(info):
        return "sorgente non registrata"
    source = str(info["source"])
    if info.get("source_type", "local") == "local":
        return Path(source).name or source
    return urlparse(source).netloc or source


def same_source(info: Optional[Dict[str, Any]], source_type: Optional[str], source: Optional[str]) -> bool:
    """True se l'indice è della sorgente data."""
    if not is_recorded(info) or not source:
        return False
    return normalize_source(info.get("source_type"), info["source"]) == normalize_source(source_type, source)


def indexed_at(info: Optional[Dict[str, Any]]) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(str(info["at"]))
    except (KeyError, TypeError, ValueError):
        return None


def format_when(info: Optional[Dict[str, Any]], now: Optional[datetime] = None) -> Optional[str]:
    """«05/12 16:38»; con l'anno se non è quello in corso."""
    dt = indexed_at(info)
    if dt is None:
        return None
    now = now or datetime.now()
    return dt.strftime("%d/%m %H:%M" if dt.year == now.year else "%d/%m/%Y %H:%M")


def format_params(info: Optional[Dict[str, Any]]) -> Optional[str]:
    """«2000/200», oppure None se non sono registrati."""
    if not info or info.get("chunk_size") is None or info.get("chunk_overlap") is None:
        return None
    return f"{int(info['chunk_size'])}/{int(info['chunk_overlap'])}"


def counts_text(document_count: int, chunk_count: int) -> str:
    """Scritto sempre così: Gilles lo legge sui fogli delle demo."""
    return f"{document_count} documenti | {chunk_count} chunks"


def banner_text(stats: Dict[str, Any], now: Optional[datetime] = None) -> str:
    """
    La riga del banner, dopo «📚 Knowledge Base ATTIVA · »:
    «Ferrolago_Brain · 80 documenti | 229 chunks · indice del 05/12 16:38 · chunk 2000/200».
    """
    info = stats.get("index") or {}
    parts = [
        source_name(info),
        counts_text(stats.get("document_count", 0), stats.get("chunk_count", 0)),
    ]
    parts.append(when_params_text(info, now))
    return " · ".join(parts)


def when_params_text(info: Optional[Dict[str, Any]], now: Optional[datetime] = None) -> str:
    """«indice del 05/12 16:38 · chunk 2000/200»; quello che manca è «non registrato»."""
    when = format_when(info, now)
    params = format_params(info)
    return " · ".join([
        f"indice del {when}" if when else f"data dell'indice: {NOT_RECORDED}",
        f"chunk {params}" if params else f"chunk: {NOT_RECORDED}",
    ])


def over_limit_text(info: Optional[Dict[str, Any]], chunk_count: int) -> Optional[str]:
    """La riga dei chunk oltre il limite dell'embedder; None se sono zero o non contati."""
    over = (info or {}).get("over_limit")
    if not over or int(over) <= 0:
        return None
    return (
        f"{int(over)} chunk su {chunk_count} superano il limite dell'embedder: "
        f"la loro coda non entra nella ricerca"
    )


def index_notes(
    stats: Dict[str, Any],
    source_type: Optional[str],
    source: Optional[str],
    chunk_size: int,
    chunk_overlap: int,
) -> List[Tuple[str, str]]:
    """
    Le righe da mostrare prima del pulsante «Indicizza»: (livello, testo), con
    livello «warning» o «info».

    - si sta per indicizzare una sorgente diversa da quella nell'indice:
      l'indice di «X» verrà sostituito;
    - la sorgente è la stessa (o non è ancora scritta) ma i cursori dei chunk
      sono diversi da quelli dell'indice: per usare i valori nuovi va rifatto.
    """
    chunk_count = stats.get("chunk_count", 0)
    if not chunk_count:
        return []
    info = stats.get("index") or {}
    counts = counts_text(stats.get("document_count", 0), chunk_count)
    source = (source or "").strip()

    if not is_recorded(info):
        if not source:
            return []
        return [(
            "warning",
            f"⚠️ Nell'indice ci sono già {counts}, di una sorgente non registrata "
            f"(indice fatto prima della 1.16.3): indicizzando verranno sostituiti.",
        )]

    if source and not same_source(info, source_type, source):
        return [(
            "warning",
            f"⚠️ La sorgente scelta qui non è quella dell'indice: indicizzandola, "
            f"l'indice di «{source_name(info)}» ({counts}) verrà sostituito "
            f"(la Knowledge Base tiene un indice solo).",
        )]

    params = format_params(info)
    if params and (int(info["chunk_size"]), int(info["chunk_overlap"])) != (int(chunk_size), int(chunk_overlap)):
        return [(
            "info",
            f"ℹ️ L'indice è stato costruito con {params}: per usare i valori nuovi "
            f"({int(chunk_size)}/{int(chunk_overlap)}) va rifatto.",
        )]
    return []


def conversation_notice(stats: Dict[str, Any], folder_path: str) -> Optional[str]:
    """
    Aprendo una conversazione salvata con la KB: None se l'indice su disco è
    della sua cartella (si usa com'è); altrimenti l'avviso per la barra
    laterale. Non si indicizza mai da soli.
    """
    info = stats.get("index") or {}
    chunk_count = stats.get("chunk_count", 0)
    name = Path(folder_path).name or folder_path
    if chunk_count and same_source(info, "local", folder_path):
        return None
    if not chunk_count:
        return (
            f"⚠️ Questa conversazione usava la cartella «{name}», ma l'indice è vuoto. "
            f"Per cercare nei documenti indicizzala con il pulsante qui sotto: "
            f"non parte da sola."
        )
    counts = counts_text(stats.get("document_count", 0), chunk_count)
    if not is_recorded(info):
        return (
            f"⚠️ Questa conversazione usava la cartella «{name}». Nell'indice ci sono "
            f"{counts} di una sorgente non registrata (indice fatto prima della 1.16.3): "
            f"le risposte cercano lì. Se non è «{name}», indicizzala con il pulsante "
            f"qui sotto: non parte da sola."
        )
    return (
        f"⚠️ Questa conversazione usava la cartella «{name}», ma l'indice è di "
        f"«{source_name(info)}» ({counts}): le risposte cercano lì. Per usare «{name}» "
        f"indicizzala con il pulsante qui sotto: non parte da sola."
    )


def seconds_per_chunk(
    info: Optional[Dict[str, Any]],
    chunk_size: int,
    default: float = DEFAULT_SECONDS_PER_CHUNK,
) -> float:
    """
    Secondi a chunk per la stima prima di indicizzare.

    Se l'ultima indicizzazione ha registrato il suo tempo, si usa quello: è
    misurato su questa macchina e con questo modello. Altrimenti il valore di
    partenza. In tutti e due i casi si adatta alla dimensione del chunk: il
    tempo cresce con la lunghezza fino al limite dell'embedder, poi resta fermo.
    """
    def weight(size) -> float:
        return min(max(int(size or 0), 1), _CHARS_AT_TOKEN_LIMIT) / _CHARS_AT_TOKEN_LIMIT

    try:
        seconds = float(info["seconds"])
        chunks = int(info["chunks"])
        measured_size = int(info["chunk_size"])
        if seconds > 0 and chunks >= 20:
            return (seconds / chunks) * weight(chunk_size) / weight(measured_size)
    except (KeyError, TypeError, ValueError):
        pass
    return default * weight(chunk_size)
