# rag/index_info.py
# DeepAiUG v1.19.1 - Che cosa c'è negli indici della Knowledge Base
# ============================================================================
# v1.17.0 — ogni sorgente ha il suo indice, cioè la sua raccolta in ChromaDB,
# con un nome stabile ricavato dal tipo e da una chiave della sorgente. Il
# registro degli indici sono le raccolte stesse con i loro metadati: niente
# file a parte che possa restare vecchio. Qui stanno i nomi delle raccolte, i
# campi e i testi; chi apre ChromaDB è rag/vector_store.py.
#
# v1.16.3:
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

import hashlib
import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse, urlunparse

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
    # v1.17.0 — un indice per sorgente
    "key",            # la chiave della sorgente, da cui viene il nome della raccolta
    "name",           # il nome da mostrare nel menu
    "kind",           # obsidian | logseq | notion | folder | mediawiki | dokuwiki
    "source_id",      # l'id in wiki_sources.yaml, se la sorgente viene da lì
    "extensions",     # le estensioni lette (cartelle e vault)
    "exclusions",     # le cartelle escluse (cartelle e vault)
    "recursive",      # sottocartelle comprese
    # v1.18.0 — «Aggiorna» e la ripresa
    "seconds_chunks", # i chunk a cui si riferiscono i secondi (dopo un «Aggiorna»: solo i ricalcolati)
    "last_update",    # il riepilogo dell'ultimo «Aggiorna», da tenere in vista
    "updating",       # 1 mentre un «Aggiorna» scrive: se resta, l'ultimo è rimasto a metà
    "building",       # 1 su una raccolta provvisoria che si riempie a gruppi: si può riprendere
    "files_total",    # i file da indicizzare (raccolta provvisoria)
    "files_done",     # i file già scritti (raccolta provvisoria)
    # v1.19.1 — i PDF che non sono entrati nell'indice
    "pdf_no_text",           # quanti PDF senza testo (scansioni: solo immagini)
    "pdf_no_text_names",     # i loro percorsi relativi (i primi PDF_NAMES_KEPT)
    "pdf_unreadable",        # quanti PDF non letti (rovinati, protetti)
    "pdf_unreadable_names",  # i loro percorsi relativi (i primi PDF_NAMES_KEPT)
)
# I campi che sono liste: nei metadati di ChromaDB stanno come testo JSON
LIST_FIELDS = ("extensions", "exclusions", "pdf_no_text_names", "pdf_unreadable_names")
# v1.19.1 — dei PDF non indicizzati si registra il numero vero e, dei nomi, al
# massimo questi: i metadati della raccolta si rileggono a ogni giro della pagina
PDF_NAMES_KEPT = 100
# quanti nomi si scrivono nel riepilogo che passa, prima di «e altri N»
PDF_NAMES_SHOWN = 10
PDF_FIELDS = ("pdf_no_text", "pdf_no_text_names", "pdf_unreadable", "pdf_unreadable_names")
PDF_ADVICE = (
    "L'app non legge il testo dentro le immagini: per farli entrare vanno passati prima "
    "da un programma di riconoscimento del testo (OCR)."
)

# v1.17.0 — i nomi delle raccolte
COLLECTION_PREFIX = "kb_"
# la raccolta unica di prima della 1.17.0: si adotta così com'è
LEGACY_COLLECTION = "wiki_knowledge_base"
# una raccolta in costruzione: prende il posto della vecchia solo alla fine
TMP_SUFFIX = ".tmp"

KIND_ICONS = {
    "obsidian": "🟣", "logseq": "🟤", "notion": "⬛", "folder": "📁",
    "local": "📁", "mediawiki": "🌐", "dokuwiki": "📘",
}
UNRECORDED_ICON = "📦"
UNRECORDED_NAME = "indice precedente (sorgente non registrata)"

NOT_RECORDED = "non registrato"

# Secondi a chunk per multilingual-e5-small sulla CPU (misura dell'Hub,
# 06/12/2026, i7 del portatile). Gli altri modelli in proporzione alla
# tabella dei secondi a file di rag/embeddings.py.
DEFAULT_SECONDS_PER_CHUNK = 0.15
# Oltre questa lunghezza l'embedder smette di leggere (512 token sono circa
# 1.500-1.800 caratteri in italiano): un chunk più lungo non costa di più.
_CHARS_AT_TOKEN_LIMIT = 1600
# Sotto questo numero di chunk il tempo misurato non si usa per la stima (e,
# dalla 1.18.0, un «Aggiorna» che ne ricalcola di meno non lo sostituisce)
MIN_CHUNKS_FOR_TIMING = 20


def to_metadata(info: Dict[str, Any]) -> Dict[str, Any]:
    """I campi dell'indice come chiavi dei metadati di ChromaDB (niente None)."""
    metadata = {}
    for k in FIELDS:
        value = info.get(k)
        if value is None:
            continue
        if k in LIST_FIELDS:
            value = json.dumps(list(value), ensure_ascii=False)
        metadata[META_PREFIX + k] = value
    return metadata


def from_metadata(metadata: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """I campi dell'indice letti dai metadati della raccolta."""
    metadata = metadata or {}
    info = {}
    for k in FIELDS:
        value = metadata.get(META_PREFIX + k)
        if value is None:
            continue
        if k in LIST_FIELDS:
            try:
                value = list(json.loads(value))
            except (TypeError, ValueError):
                continue
        info[k] = value
    return info


def strip_credentials(url: str) -> str:
    """
    v1.17.0 — L'indirizzo senza nome utente e password («https://u:p@wiki» →
    «https://wiki»), e senza la parte dopo «?» o «#», dove a volte finisce un
    token: nei metadati e nei nomi delle raccolte non entra nessuna credenziale.
    """
    url = str(url or "").strip()
    try:
        parts = urlparse(url)
    except ValueError:
        return url
    if not parts.netloc:
        return url
    host = parts.netloc.rsplit("@", 1)[-1]
    return urlunparse((parts.scheme, host, parts.path, "", "", ""))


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
    return strip_credentials(source).rstrip("/")


def _adapter_type(adapter) -> str:
    if getattr(adapter, "folder_path", None):
        return "local"
    kind = type(adapter).__name__.lower()
    if "mediawiki" in kind:
        return "mediawiki"
    if "dokuwiki" in kind:
        return "dokuwiki"
    return str(getattr(adapter, "name", "sorgente")).lower()


def describe_adapter(adapter) -> Tuple[str, str]:
    """(tipo, sorgente) dell'adapter: la cartella locale o l'indirizzo della wiki."""
    source_type = _adapter_type(adapter)
    if source_type == "local":
        return "local", normalize_source("local", adapter.folder_path)
    url = getattr(adapter, "wiki_url", "") or (getattr(adapter, "config", None) or {}).get("url", "")
    return source_type, normalize_source(source_type, url)


# ----------------------------------------------------------------------------
# v1.17.0 — un indice per sorgente: la chiave e il nome della raccolta
# ----------------------------------------------------------------------------

def source_key(
    source_type: Optional[str],
    source: Optional[str],
    api_path: Optional[str] = None,
    namespaces=None,
) -> str:
    """
    La chiave della sorgente, da cui viene il nome della raccolta.

    - cartelle e vault: il percorso assoluto risolto (la stessa cartella
      scritta con la barra finale, in modo relativo o con «~» dà la stessa
      chiave);
    - MediaWiki: l'indirizzo più il percorso dell'API;
    - DokuWiki: l'indirizzo più i namespace.
    Mai le credenziali.
    """
    source_type = source_type or "local"
    base = normalize_source(source_type, source)
    if not base or source_type == "local":
        return base
    if source_type == "mediawiki":
        path = "/" + str(api_path or "/w/api.php").strip().strip("/")
        return f"{base}|{path}"
    if source_type == "dokuwiki":
        spaces = sorted(str(n).strip() for n in (namespaces or []) if str(n).strip())
        return f"{base}|{','.join(spaces)}"
    return base


def _slug(text: str, limit: int = 24) -> str:
    """Solo [a-z0-9-]: i nomi delle raccolte di ChromaDB non accettano altro."""
    plain = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode("ascii")
    plain = re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")
    return plain[:limit].strip("-") or "sorgente"


def collection_name(source_type: Optional[str], key: str) -> str:
    """
    Il nome stabile della raccolta di una sorgente:
    «kb_<tipo>_<nome leggibile>_<impronta della chiave>», per esempio
    «kb_local_ferrolago-brain_3f2a9c0d1b7e».

    ChromaDB 1.4.1 accetta da 3 a 512 caratteri fra [a-zA-Z0-9._-], con una
    lettera o una cifra all'inizio e alla fine: il nome leggibile serve solo a
    chi guarda dentro il database, a distinguere le sorgenti è l'impronta.
    """
    source_type = _slug(source_type or "local", 12)
    if source_type == "local":
        readable = Path(key).name or key
    else:
        readable = urlparse(key.split("|", 1)[0]).netloc or key
    digest = hashlib.sha1(f"{source_type}\n{key}".encode("utf-8")).hexdigest()[:12]
    return f"{COLLECTION_PREFIX}{source_type}_{_slug(readable)}_{digest}"


def is_index_collection(name: str) -> bool:
    """True per le raccolte che sono indici della Knowledge Base (non le provvisorie)."""
    if name.endswith(TMP_SUFFIX):
        return False
    return name == LEGACY_COLLECTION or name.startswith(COLLECTION_PREFIX)


def adapter_fields(adapter) -> Dict[str, Any]:
    """
    Che cosa si registra di una sorgente quando la si indicizza: tipo,
    sorgente, chiave, nome da mostrare, e per cartelle e vault estensioni,
    esclusioni e ricorsione (servono a «Rifai l'indice» e, dal giro 13, a
    capire quando l'aggiornamento parziale non vale). Mai password o token.
    """
    source_type, source = describe_adapter(adapter)
    config = getattr(adapter, "config", None) or {}
    fields: Dict[str, Any] = {"source_type": source_type, "source": source}
    if source_type == "local":
        from .vault import detect_vault_type, exclusion_patterns

        fields["key"] = source_key("local", source)
        fields["kind"] = detect_vault_type(source).get("type", "folder")
        fields["name"] = str(config.get("display_name") or Path(source).name or source)
        fields["extensions"] = [str(e) for e in (getattr(adapter, "extensions", None) or [])]
        fields["exclusions"] = exclusion_patterns(source, getattr(adapter, "exclude_patterns", None))
        fields["recursive"] = bool(getattr(adapter, "recursive", True))
    else:
        fields["key"] = source_key(
            source_type, source,
            api_path=getattr(adapter, "api_path", None),
            namespaces=getattr(adapter, "namespaces", None),
        )
        fields["kind"] = source_type
        fields["name"] = str(config.get("display_name") or urlparse(source).netloc or source)
    if config.get("source_id"):
        fields["source_id"] = str(config["source_id"])
    return fields


def is_recorded(info: Optional[Dict[str, Any]]) -> bool:
    """False per un indice costruito prima della 1.16.3 (senza sorgente registrata)."""
    return bool(info and info.get("source"))


def source_name(info: Optional[Dict[str, Any]]) -> str:
    """Il nome breve della sorgente: quello registrato, la cartella, o l'host della wiki."""
    if not is_recorded(info):
        return "sorgente non registrata"
    if info.get("name"):
        return str(info["name"])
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


def adoption_fields(info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Che cosa si aggiunge ai dati di un indice fatto con la 1.16.3 quando lo si
    adotta: la chiave della sorgente e, per una cartella che c'è ancora, il
    tipo di vault. I chunk non si toccano e non si ricalcola niente.
    """
    source_type = info.get("source_type", "local")
    fields: Dict[str, Any] = {"key": source_key(source_type, info["source"])}
    if source_type != "local":
        fields["kind"] = source_type
    elif Path(str(info["source"])).is_dir():
        from .vault import detect_vault_type

        fields["kind"] = detect_vault_type(str(info["source"])).get("type", "folder")
    return fields


def info_key(info: Optional[Dict[str, Any]]) -> str:
    """La chiave della sorgente di un indice (ricavata, per gli indici della 1.16.3)."""
    if not is_recorded(info):
        return ""
    return str(info.get("key") or source_key(info.get("source_type"), info["source"]))


def find_entry(entries: List[Dict[str, Any]], source_type: Optional[str], key: str) -> Optional[Dict[str, Any]]:
    """L'indice di una sorgente fra quelli che ci sono, o None."""
    if not key:
        return None
    source_type = source_type or "local"
    for entry in entries:
        info = entry.get("info") or {}
        if info.get("source_type", "local") == source_type and info_key(info) == key:
            return entry
    return None


def kind_icon(info: Optional[Dict[str, Any]]) -> str:
    if not is_recorded(info):
        return UNRECORDED_ICON
    return KIND_ICONS.get(str(info.get("kind") or info.get("source_type") or "local"), "📄")


def entry_name(entry: Dict[str, Any]) -> str:
    info = entry.get("info") or {}
    return source_name(info) if is_recorded(info) else UNRECORDED_NAME


def entry_label(entry: Dict[str, Any], now: Optional[datetime] = None) -> str:
    """
    La riga del menu «Indice in uso»:
    «🟣 Ferrolago_Brain · 80 doc · 392 chunk · 06/12».
    """
    info = entry.get("info") or {}
    parts = [
        f"{kind_icon(info)} {entry_name(entry)}",
        f"{entry.get('document_count', 0)} doc",
        f"{entry.get('chunk_count', 0)} chunk",
    ]
    dt = indexed_at(info)
    if dt is not None:
        now = now or datetime.now()
        parts.append(dt.strftime("%d/%m" if dt.year == now.year else "%d/%m/%Y"))
    if entry.get("stale"):
        parts.append("da rifare")
    return " · ".join(parts)


def stale_text(entry: Dict[str, Any], active_model: str) -> str:
    """Un indice fatto con un altro modello degli embedding: non si azzera, si dice."""
    made_with = entry.get("embedding_model") or "un modello non registrato"
    return (
        f"⚠️ L'indice di «{entry_name(entry)}» è da rifare: è stato costruito con "
        f"{_short_model(made_with)}, ora il modello è {_short_model(active_model)}. "
        f"Finché non lo rifai non si può interrogare; i suoi dati restano sul disco."
    )


def _short_model(tag: str) -> str:
    return str(tag).rsplit("/", 1)[-1]


def new_source_plan(
    existing: Optional[Dict[str, Any]],
    wanted: Dict[str, Any],
    active_model: str = "",
    interrupted: bool = False,
) -> Dict[str, Any]:
    """
    v1.19.1 — Che cosa farà il pulsante di «Indicizza una sorgente nuova» con
    la sorgente scritta: {"mode": "new" | "update" | "rebuild", "reasons": [...],
    "why": una frase, quando si rifà per un motivo che non è un parametro cambiato}.

    - nessun indice: "new";
    - una cartella o un vault con un indice fatto con gli stessi parametri
      (dimensione dei chunk, sovrapposizione, estensioni, sottocartelle: gli
      stessi confronti di «Aggiorna», vedi rebuild_reasons) e lo stesso
      modello degli embedding: "update", cioè solo i file nuovi, cambiati e
      tolti. Le cartelle escluse non contano: se sono diverse si salvano e ci
      pensa l'aggiornamento;
    - tutto il resto: "rebuild", come fino alla 1.19.0. Una wiki (non ha
      «Aggiorna»), un indice senza i dati che servono (fatto prima della
      1.17.0), un'indicizzazione di questa sorgente rimasta a metà (il
      pulsante riparte da capo: per continuare c'è «Riprendi»).
    """
    if existing is None:
        return {"mode": "new", "reasons": []}
    info = existing.get("info") or {}
    if info.get("source_type", "local") != "local":
        return {"mode": "rebuild", "reasons": []}
    if interrupted:
        return {"mode": "rebuild", "reasons": []}
    if info.get("extensions") is None or info.get("chunk_size") is None:
        return {"mode": "rebuild", "reasons": [], "why": (
            "è stato costruito prima della versione 1.17.0 e non ha i dati che servono per "
            "aggiornarlo a pezzi"
        )}
    reasons = rebuild_reasons(info, wanted)
    if existing.get("stale"):
        reasons.append(model_reason(existing, active_model))
    return {"mode": "rebuild" if reasons else "update", "reasons": reasons}


def model_reason(entry: Dict[str, Any], active_model: str) -> str:
    """«il modello degli embedding (era X, ora Y)»: perché un indice non si aggiorna a pezzi."""
    return (
        f"il modello degli embedding (era {_short_model(entry.get('embedding_model') or 'non registrato')}, "
        f"ora {_short_model(active_model)})"
    )


def new_source_note(
    entries: List[Dict[str, Any]],
    source_type: Optional[str],
    key: str,
    chunk_size: int,
    chunk_overlap: int,
    plan: Optional[Dict[str, Any]] = None,
    estimate: Optional[str] = None,
) -> Optional[str]:
    """
    La riga prima del pulsante, in «Indicizza una sorgente nuova»: se la
    sorgente scritta ha già un indice dice che cosa gli succederà (non se ne
    fa un doppione); se no, dice che gli altri indici restano.

    v1.19.1 — con `plan` (vedi new_source_plan) per cartelle e vault dice
    quale delle due cose farà il pulsante: «verrà aggiornato, solo i file
    cambiati», oppure «verrà rifatto, perché è cambiato: …», con la stima
    (`estimate`, già scritta: «circa 392 chunk, ~1 min»), in una frase a parte.
    """
    if not key:
        return None
    existing = find_entry(entries, source_type, key)
    if existing is None:
        if not entries:
            return None
        return "ℹ️ Questa sorgente non ha ancora un indice: gli altri indici restano come sono."
    info = existing.get("info") or {}
    dt = indexed_at(info)
    when = f" del {dt.strftime('%d/%m')}" if dt else ""
    head = f"ℹ️ «{entry_name(existing)}» ha già un indice{when}: "
    plan = plan or {}
    if plan.get("mode") == "update":
        return head + (
            "verrà aggiornato, solo i file cambiati (nuovi, cambiati e tolti). "
            "Gli altri restano come sono, senza ricalcolo."
        )
    tail = " Quello di adesso resta finché il nuovo non è completo."
    if plan.get("reasons") or plan.get("why"):
        why = ("perché è cambiato: " + "; ".join(plan["reasons"])) if plan.get("reasons") else f"perché {plan['why']}"
        text = head + f"verrà rifatto, {why}."
        if estimate:
            text += f" Stima: {estimate}."
        return text + tail
    text = head + "verrà rifatto"
    params = format_params(info)
    new_params = f"{int(chunk_size)}/{int(chunk_overlap)}"
    if params and params != new_params:
        text += f" con chunk {new_params} (ora è {params})"
    return text + "." + tail


def conversation_notice(
    found: Optional[Dict[str, Any]],
    active: Optional[Dict[str, Any]],
    folder_path: str,
) -> Optional[str]:
    """
    Aprendo una conversazione salvata con la KB: None se la sua cartella ha un
    indice (lo si attiva e si usa com'è); altrimenti l'avviso per la barra
    laterale. Non si indicizza mai da soli.
    """
    if found is not None:
        return None
    name = Path(folder_path).name or folder_path
    how = (
        f"Per usare «{name}» aprila in «➕ Indicizza una sorgente nuova»: "
        f"l'indicizzazione non parte da sola."
    )
    if active is None:
        return (
            f"⚠️ Questa conversazione usava la cartella «{name}», che non ha un indice, "
            f"e non c'è nessun altro indice: le risposte non cercano nei documenti. {how}"
        )
    counts = counts_text(active.get("document_count", 0), active.get("chunk_count", 0))
    return (
        f"⚠️ Questa conversazione usava la cartella «{name}», che non ha un indice. "
        f"L'indice in uso è «{entry_name(active)}» ({counts}): le risposte cercano lì. {how}"
    )


def rebuild_estimate(info: Dict[str, Any], chunk_size: int, default: float) -> Tuple[int, float]:
    """
    (chunk, secondi) stimati per «Rifai l'indice», senza leggere la sorgente:
    i chunk dell'indice di adesso, in proporzione se cambia la dimensione, per
    i secondi a chunk misurati l'ultima volta.
    """
    chunks = int(info.get("chunks") or 0)
    old_size = int(info.get("chunk_size") or 0)
    if old_size and chunk_size and old_size != int(chunk_size):
        chunks = int(round(chunks * old_size / int(chunk_size)))
    return chunks, chunks * seconds_per_chunk(info, chunk_size, default=default)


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
        # v1.18.0 — dopo un «Aggiorna» i secondi sono dei soli chunk ricalcolati
        chunks = int(info.get("seconds_chunks") or info["chunks"])
        measured_size = int(info["chunk_size"])
        if seconds > 0 and chunks >= MIN_CHUNKS_FOR_TIMING:
            return (seconds / chunks) * weight(chunk_size) / weight(measured_size)
    except (KeyError, TypeError, ValueError):
        pass
    return default * weight(chunk_size)


# ----------------------------------------------------------------------------
# v1.18.0 — «Aggiorna» (solo i file cambiati) e la ripresa: i testi
# ----------------------------------------------------------------------------

def thousands(number) -> str:
    """«2.929»: i numeri grandi con il punto, come si scrivono in italiano."""
    return f"{int(number):,}".replace(",", ".")


def _plural(number: int, one: str, many: str) -> str:
    return f"{thousands(number)} {one if int(number) == 1 else many}"


def format_seconds(seconds: float) -> str:
    """«6 s», «2 min 05 s», «1 h 10 min»."""
    s = int(round(float(seconds)))
    if s < 1:
        return "meno di 1 s"
    if s < 60:
        return f"{s} s"
    if s < 3600:
        return f"{s // 60} min {s % 60:02d} s"
    return f"{s // 3600} h {(s % 3600) // 60:02d} min"


def found_text(counts: Dict[str, int]) -> str:
    """
    Che cosa ha trovato «Aggiorna» confrontando la cartella con l'indice:
    «3 nuovi, 2 cambiati, 1 tolto, 2.894 invariati»; in più, solo se ci sono,
    i file toccati senza cambiare contenuto e quelli rimasti a metà. Dei file
    tolti dice quanti lo sono perché ora sono esclusi o nascosti (v1.19.0):
    «93 tolti (85 perché ora esclusi o nascosti)».
    """
    removed = _plural(counts.get("removed", 0), "tolto", "tolti")
    if counts.get("excluded"):
        # v1.19.0 — sul disco ci sono ancora: sono in una cartella esclusa o nascosti
        removed += f" ({thousands(counts['excluded'])} perché ora "
        removed += ("escluso o nascosto)" if int(counts["excluded"]) == 1 else "esclusi o nascosti)")
    parts = [
        _plural(counts.get("new", 0), "nuovo", "nuovi"),
        _plural(counts.get("changed", 0), "cambiato", "cambiati"),
        removed,
        _plural(counts.get("unchanged", 0), "invariato", "invariati"),
    ]
    if counts.get("touched"):
        parts.append(_plural(counts["touched"], "toccato senza cambiare", "toccati senza cambiare"))
    if counts.get("half"):
        parts.append(_plural(counts["half"], "rimasto a metà e completato", "rimasti a metà e completati"))
    return ", ".join(parts)


def update_summary(counts: Dict[str, int], computed: int, seconds: float, reused: int = 0) -> str:
    """
    Il riepilogo di un «Aggiorna»:
    «3 nuovi, 2 cambiati, 1 tolto, 2.894 invariati · 41 chunk ricalcolati in 6 s».
    """
    if computed:
        work = f"{_plural(computed, 'chunk ricalcolato', 'chunk ricalcolati')} in {format_seconds(seconds)}"
    else:
        work = "nessun chunk ricalcolato"
    if reused:
        work += f", {_plural(reused, 'riusato', 'riusati')} da file uguali"
    return f"{found_text(counts)} · {work}"


def nothing_to_update_text(unchanged: int) -> str:
    return f"Niente da aggiornare: {_plural(unchanged, 'file invariato', 'file invariati')}"


def exclusions_saved_text(shown: str, preview: Dict[str, Any]) -> str:
    """
    v1.19.0 — La riga dopo «Salva» del campo «Cartelle escluse»: quanti file
    usciranno e quanti entreranno al prossimo «Aggiorna». Non è partito niente.
    """
    text = f"✅ Cartelle escluse di «{shown}» salvate. "
    out, incoming = preview.get("out"), preview.get("incoming")
    if out is None or incoming is None:
        return text + "Valgono dal prossimo «🔄 Aggiorna»: non è partito niente."
    if not out and not incoming:
        return text + "Al prossimo «🔄 Aggiorna» non cambia nessun file. Non è partito niente."
    return text + (
        f"Al prossimo «🔄 Aggiorna» {_plural(out, 'file uscirà', 'file usciranno')} dall'indice e "
        f"{_plural(incoming, 'entrerà', 'entreranno')}. Non è partito niente: premi «🔄 Aggiorna» quando vuoi."
    )


# ----------------------------------------------------------------------------
# v1.19.1 — i PDF che non entrano nell'indice: senza testo, o non letti
# ----------------------------------------------------------------------------

def pdf_fields(skipped: Optional[Dict[str, List[str]]]) -> Dict[str, Any]:
    """
    I quattro campi da registrare con l'indice, da {"no_text": [...],
    "unreadable": [...]}. Sempre tutti e quattro: None dove non c'è niente,
    così il dato di prima sparisce (vedi to_metadata).
    """
    skipped = skipped or {}
    fields: Dict[str, Any] = {}
    for key in ("no_text", "unreadable"):
        names = sorted(str(n) for n in (skipped.get(key) or []))
        fields[f"pdf_{key}"] = len(names) or None
        fields[f"pdf_{key}_names"] = names[:PDF_NAMES_KEPT] or None
    return fields


def pdf_skipped(info: Optional[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """I PDF non indicizzati registrati con un indice: {"no_text": {"count", "names"}, "unreadable": {...}}."""
    info = info or {}
    result = {}
    for key in ("no_text", "unreadable"):
        names = [str(n) for n in (info.get(f"pdf_{key}_names") or [])]
        try:
            count = int(info.get(f"pdf_{key}") or 0)
        except (TypeError, ValueError):
            count = 0
        result[key] = {"count": max(count, len(names)), "names": names}
    return result


def _names_text(names: List[str], count: int, shown: int = PDF_NAMES_SHOWN) -> str:
    """«a.pdf, b.pdf e altri 3»: i primi `shown`, poi quanti ne restano."""
    text = ", ".join(names[:shown])
    rest = int(count) - min(len(names), shown)
    if rest > 0:
        text += f" e {'altro' if rest == 1 else 'altri'} {thousands(rest)}" if text else f"{thousands(rest)}"
    return text


def pdf_counts_text(info: Optional[Dict[str, Any]]) -> Optional[str]:
    """
    La riga che resta sotto le statistiche dell'indice: «2 PDF senza testo,
    non indicizzati», «1 PDF non letto», o tutte e due. None se non ce ne sono.
    """
    skipped = pdf_skipped(info)
    parts = []
    if skipped["no_text"]["count"]:
        n = skipped["no_text"]["count"]
        parts.append(f"{thousands(n)} PDF senza testo, non {'indicizzato' if n == 1 else 'indicizzati'}")
    if skipped["unreadable"]["count"]:
        n = skipped["unreadable"]["count"]
        parts.append(f"{thousands(n)} PDF non {'letto' if n == 1 else 'letti'}")
    return " · ".join(parts) or None


def pdf_notice(info: Optional[Dict[str, Any]]) -> Optional[str]:
    """
    L'avviso nel riepilogo di un'indicizzazione e di «Aggiorna»:
    «⚠️ 2 PDF senza testo, non indicizzati: a.pdf, b.pdf. L'app non legge…
    1 PDF non letto (rovinato o protetto): c.pdf.» None se non ce ne sono.
    """
    skipped = pdf_skipped(info)
    sentences = []
    item = skipped["no_text"]
    if item["count"]:
        n = item["count"]
        sentences.append(
            f"{thousands(n)} PDF senza testo, non {'indicizzato' if n == 1 else 'indicizzati'}: "
            f"{_names_text(item['names'], n)}. {PDF_ADVICE}"
        )
    item = skipped["unreadable"]
    if item["count"]:
        n = item["count"]
        sentences.append(
            f"{thousands(n)} PDF non {'letto' if n == 1 else 'letti'} "
            f"({'rovinato o protetto' if n == 1 else 'rovinati o protetti'}): "
            f"{_names_text(item['names'], n)}."
        )
    return ("⚠️ " + " ".join(sentences)) if sentences else None


def rebuild_reasons(info: Dict[str, Any], wanted: Dict[str, Any]) -> List[str]:
    """
    Quando l'aggiornamento parziale non vale: che cosa è diverso fra i dati
    registrati con l'indice (`info`) e quelli con cui si lavorerebbe adesso
    (`wanted`: chunk_size, chunk_overlap, extensions, recursive).
    Lista vuota se è tutto uguale. Il modello degli embedding lo confronta
    chi apre ChromaDB (vedi «stale»).

    v1.19.0 — le cartelle escluse non sono più un motivo: se cambiano basta
    «Aggiorna», che toglie i file usciti e aggiunge quelli entrati.
    """
    reasons = []
    for key, label in (("chunk_size", "la dimensione dei chunk"), ("chunk_overlap", "la sovrapposizione")):
        if wanted.get(key) is None or info.get(key) is None:
            continue
        if int(wanted[key]) != int(info[key]):
            reasons.append(f"{label} (era {int(info[key])}, ora {int(wanted[key])})")
    for key, label in (("extensions", "le estensioni"),):
        if wanted.get(key) is None or info.get(key) is None:
            continue
        old, new = sorted(str(v) for v in info[key]), sorted(str(v) for v in wanted[key])
        if old != new:
            reasons.append(f"{label} (erano {', '.join(old) or 'nessuna'}; ora {', '.join(new) or 'nessuna'})")
    if wanted.get("recursive") is not None and info.get("recursive") is not None:
        if bool(wanted["recursive"]) != bool(info["recursive"]):
            reasons.append("le sottocartelle (prima " + ("comprese" if info["recursive"] else "escluse")
                           + ", ora " + ("comprese" if wanted["recursive"] else "escluse") + ")")
    return reasons


def interrupted_text(item: Dict[str, Any]) -> str:
    """«Indicizzazione di «X» interrotta: 1.240 file su 2.929»."""
    info = item.get("info") or {}
    text = f"Indicizzazione di «{source_name(info)}» interrotta"
    total = int(info.get("files_total") or 0)
    if total:
        text += f": {thousands(int(info.get('files_done') or 0))} file su {thousands(total)}"
    return text


# ----------------------------------------------------------------------------
# v1.18.1 — le cartelle di indici vecchi rimaste sul disco («Libera spazio»)
# ----------------------------------------------------------------------------

def format_mb(size_bytes) -> str:
    """«176 MB», «4,3 MB», «meno di 0,1 MB»."""
    mb = float(size_bytes or 0) / (1024 * 1024)
    if mb >= 10:
        return f"{thousands(round(mb))} MB"
    if mb >= 0.1:
        return f"{mb:.1f}".replace(".", ",") + " MB"
    return "meno di 0,1 MB"


def _old_folders(count: int) -> str:
    return _plural(count, "cartella di un indice vecchio", "cartelle di indici vecchi")


def orphans_text(count: int, size_bytes: int) -> str:
    """«40 cartelle di indici vecchi, 176 MB»."""
    return f"{_old_folders(count)}, {format_mb(size_bytes)}"


def cleaned_text(result: Dict[str, Any]) -> str:
    """Il riepilogo di «Libera spazio»: quante cartelle e quanti MB ha tolto."""
    count, failed = int(result.get("count") or 0), int(result.get("failed") or 0)
    if result.get("blocked"):
        return f"ℹ️ Spazio non liberato: {result['blocked']}."
    text = (
        f"🧹 Spazio liberato: {'tolta' if count == 1 else 'tolte'} "
        f"{orphans_text(count, result.get('bytes') or 0)}."
        if count else "ℹ️ Nessuna cartella tolta."
    )
    if failed:
        text += (f" {_plural(failed, 'cartella non si è lasciata', 'cartelle non si sono lasciate')} "
                 f"cancellare: riprova dopo aver riavviato l'app.")
    return text
