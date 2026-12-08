# core/kb_chat_indexer.py
# DeepAiUG v1.15.0 - Indicizzazione chat salvate come KB epistemica
# ============================================================================
# Gestisce la collection ChromaDB "deepaiug_chat_kb" separata dalla wiki.
# Pattern replicato da rag/vector_store.py, con metadati specifici per chat.
# v1.15.0: usa embedding multilingua e5-small (vedi rag/embeddings.py).
# ============================================================================

import hashlib
import json
import math
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional

from config import KNOWLEDGE_BASE_DIR
from core.persistence import (
    delete_conversation,
    get_conversation_filename,
    get_kb_metadata,
    list_saved_conversations,
    load_conversation,
)
from rag import chroma_folders
from rag.embeddings import (
    get_embedding_function,
    get_embeddings_helper,
    get_active_model_tag,
    embedding_unavailable,
)

CHAT_KB_META_FILE = KNOWLEDGE_BASE_DIR / "chat_kb_meta.json"

CHAT_KB_COLLECTION = "deepaiug_chat_kb"
CHAT_KB_PERSIST_PATH = str(KNOWLEDGE_BASE_DIR / "chat_kb_vectorstore")
CHROMA_BATCH_SIZE = 500

# Separatore tra turni nella serializzazione dei messaggi
TURN_SEPARATOR = "\n\n---\n\n"

# Boost per rilevanza nel retrieval
RILEVANZA_BOOST = {1: 1.0, 2: 1.15, 3: 1.30}


def _get_chroma_collection(need_embeddings: bool = True):
    """
    Ottiene la collection ChromaDB per le chat-KB.
    Usa lo stesso pattern di SimpleVectorStore: PersistentClient + get_or_create.

    v1.15.0 — passa embedding_function multilingua e gestisce migrazione
    automatica se cambia il modello di embedding (re-indicizzazione richiesta).

    v1.16.1 — se il modello configurato non si carica, (None, None): la KB
    Chat non si usa e non si tocca. Con need_embeddings=False (togliere i
    pezzi di una chat eliminata, contare) si apre la collection esistente
    senza modello e senza migrazione: non si crea né si cancella niente.

    Returns:
        Tupla (client, collection) o (None, None) se ChromaDB non disponibile.
    """
    try:
        import chromadb

        if embedding_unavailable():
            if need_embeddings or not Path(CHAT_KB_PERSIST_PATH).is_dir():
                return None, None
            client = chromadb.PersistentClient(path=CHAT_KB_PERSIST_PATH)
            try:
                return client, client.get_collection(name=CHAT_KB_COLLECTION)
            except Exception:
                return None, None

        Path(CHAT_KB_PERSIST_PATH).mkdir(parents=True, exist_ok=True)
        client = chromadb.PersistentClient(path=CHAT_KB_PERSIST_PATH)

        embedding_fn = get_embedding_function()
        active_tag = get_active_model_tag()

        # Migrazione: ricrea se modello diverso (o legacy senza tag)
        try:
            existing = client.get_collection(name=CHAT_KB_COLLECTION)
            stored_tag = (existing.metadata or {}).get("embedding_model")
            if stored_tag != active_tag:
                legacy_label = stored_tag or "<legacy/sconosciuto>"
                print(
                    f"⚠️ Embedding model chat-KB cambiato ({legacy_label} → {active_tag}). "
                    f"Reset collection — re-indicizzazione richiesta."
                )
                _delete_collection_and_folder(client)
        except Exception:
            pass  # collection non esistente, ok

        collection_kwargs = {
            "name": CHAT_KB_COLLECTION,
            "metadata": {
                "description": "Knowledge Base epistemica da chat salvate",
                "embedding_model": active_tag,
            },
        }
        if embedding_fn is not None:
            collection_kwargs["embedding_function"] = embedding_fn

        collection = client.get_or_create_collection(**collection_kwargs)
        return client, collection
    except ImportError:
        print("⚠️ ChromaDB non installato. Chat KB non disponibile.")
        return None, None
    except Exception as e:
        print(f"⚠️ Errore inizializzazione ChromaDB chat-KB: {e}")
        return None, None


def _delete_collection_and_folder(client) -> List[str]:
    """
    v1.19.0 — Toglie la raccolta della KB Chat e, dal disco, la cartella del
    suo indice: fino alla 1.18.1 la cartella restava (una a ogni cambio del
    modello degli embedding). La regola è quella di rag/chroma_folders.py:
    figlia diretta di chat_kb_vectorstore, nome a UUID, non un collegamento,
    non un segmento vivo nel database riletto dopo aver tolto la raccolta; se
    il database non si legge non si cancella niente. Se la cancellazione
    fallisce si va avanti: la cartella resta per «Libera spazio».
    Torna i nomi delle cartelle tolte.
    """
    folders = []
    try:
        folders = chroma_folders.segment_ids(CHAT_KB_PERSIST_PATH, CHAT_KB_COLLECTION)
    except Exception as e:  # noqa: BLE001 - senza i nomi la cartella resta, e basta
        print(f"⚠️ Cartella della KB Chat non trovata nel database: {e}")
    client.delete_collection(CHAT_KB_COLLECTION)
    try:
        return chroma_folders.remove_folders(
            CHAT_KB_PERSIST_PATH, folders, chroma_folders.live_segment_ids(CHAT_KB_PERSIST_PATH)
        )
    except Exception as e:  # noqa: BLE001 - l'app non si rompe per una cartella
        print(f"⚠️ Cartella della KB Chat tolta non cancellata (resta per «Libera spazio»): {e}")
        return []


def chat_kb_orphan_folders() -> Dict[str, Any]:
    """
    v1.19.0 — Le cartelle di indici vecchi rimaste in chat_kb_vectorstore:
    {"count", "bytes", "names"}. Solo lettura: non apre ChromaDB e non crea
    la cartella se non c'è.
    """
    if not (Path(CHAT_KB_PERSIST_PATH) / "chroma.sqlite3").is_file():
        return chroma_folders.empty_orphans()
    return chroma_folders.find_orphans(
        CHAT_KB_PERSIST_PATH, chroma_folders.live_segment_ids(CHAT_KB_PERSIST_PATH)
    )


def remove_chat_kb_orphan_folders() -> Dict[str, int]:
    """
    v1.19.0 — «Libera spazio» per la KB Chat: cancella le cartelle di
    chat_kb_orphan_folders(). Mai da sola: la chiama il pulsante, dopo la
    conferma. Torna {"count", "bytes", "failed"}.
    """
    if not (Path(CHAT_KB_PERSIST_PATH) / "chroma.sqlite3").is_file():
        return {"count": 0, "bytes": 0, "failed": 0}
    return chroma_folders.remove_orphans(
        CHAT_KB_PERSIST_PATH, lambda: chroma_folders.live_segment_ids(CHAT_KB_PERSIST_PATH)
    )


def _serialize_chat_messages(messages: List[Dict[str, Any]]) -> str:
    """
    Serializza i messaggi di una chat in un testo unico per il chunking.
    Ogni turno include ruolo + contenuto, separati da TURN_SEPARATOR.
    """
    parts = []
    for msg in messages:
        role = msg.get("role", "unknown")
        content = msg.get("content", "")
        if not content.strip():
            continue
        role_label = "Utente" if role == "user" else "Assistente"
        parts.append(f"[{role_label}]\n{content}")
    return TURN_SEPARATOR.join(parts)


def _chunk_text(text: str, chunk_size: int = 1000, chunk_overlap: int = 200) -> List[str]:
    """
    Chunking semplice del testo serializzato.
    Preferisce spezzare sui TURN_SEPARATOR, poi su doppia newline, poi su punto.
    """
    if len(text) <= chunk_size:
        return [text] if text.strip() else []

    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size

        if end >= len(text):
            chunk = text[start:].strip()
            if chunk:
                chunks.append(chunk)
            break

        # Cerca il miglior punto di split
        window = text[start:end]
        best = -1
        for sep in [TURN_SEPARATOR, "\n\n", "\n", ". ", " "]:
            pos = window.rfind(sep, len(window) // 3)
            if pos > 0:
                best = pos + len(sep)
                break

        if best <= 0:
            best = chunk_size

        chunk = text[start : start + best].strip()
        if chunk:
            chunks.append(chunk)

        start = start + best - chunk_overlap
        if start <= (start - best + chunk_overlap):
            start += 1  # safety

    return chunks


def _chunk_id(chat_id: str, chunk_index: int, text: str) -> str:
    """Genera un ID univoco e deterministico per un chunk di chat."""
    raw = f"chat_kb_{chat_id}_{chunk_index}_{text[:50]}"
    return hashlib.md5(raw.encode()).hexdigest()


# ============================================================================
# API PUBBLICA
# ============================================================================


def index_chat_to_kb(chat_json: dict) -> int:
    """
    Indicizza una singola chat nella collection deepaiug_chat_kb.

    Prerequisito: chat_json deve avere kb_metadata.includi_in_kb == True.
    Prima rimuove eventuali chunk precedenti della stessa chat (re-index pulito).

    Args:
        chat_json: Dizionario completo della chat (come da load_conversation)

    Returns:
        Numero di chunk indicizzati, 0 se skip o errore.
    """
    kb_meta = get_kb_metadata(chat_json)
    if not kb_meta.get("includi_in_kb"):
        return 0

    chat_id = chat_json.get("conversation_id", "")
    if not chat_id:
        return 0

    _, collection = _get_chroma_collection()
    if collection is None:
        return 0

    # Rimuovi chunk precedenti (re-index pulito)
    _remove_by_chat_id(collection, chat_id)

    # Serializza e chunka
    messages = chat_json.get("messages", [])
    if not messages:
        return 0

    text = _serialize_chat_messages(messages)
    if not text.strip():
        return 0

    chunks = _chunk_text(text)
    if not chunks:
        return 0

    # Metadati condivisi per tutti i chunk di questa chat
    chat_titolo = chat_json.get("titolo", chat_json.get("conversation_id", ""))
    chat_data = chat_json.get("created_at", "")
    rilevanza = kb_meta.get("rilevanza", 1)
    tipo_csv = ",".join(kb_meta.get("tipo", []))

    # Batch upsert
    total = len(chunks)
    n_batches = math.ceil(total / CHROMA_BATCH_SIZE)

    helper = get_embeddings_helper()  # None se sentence-transformers non disp.

    for b in range(n_batches):
        s = b * CHROMA_BATCH_SIZE
        e = min(s + CHROMA_BATCH_SIZE, total)
        batch = chunks[s:e]

        ids = [_chunk_id(chat_id, s + i, c) for i, c in enumerate(batch)]
        documents = list(batch)
        metadatas = [
            {
                "source": "chat_salvata",
                "chat_id": chat_id,
                "chat_titolo": chat_titolo,
                "rilevanza": rilevanza,
                "tipo": tipo_csv,
                "data": chat_data,
                "chunk_index": s + i,
            }
            for i in range(len(batch))
        ]

        # v1.15.0 — pre-computa embedding con prefix "passage:" se helper disp.
        add_kwargs = {"ids": ids, "documents": documents, "metadatas": metadatas}
        if helper is not None:
            add_kwargs["embeddings"] = helper.encode_passages(documents)

        try:
            collection.add(**add_kwargs)
        except Exception as exc:
            print(f"❌ Errore batch ChromaDB chat-KB: {exc}")
            return 0

    return total


def remove_chat_from_kb(chat_id: str) -> bool:
    """
    Rimuove tutti i chunk di una chat dalla collection.

    Args:
        chat_id: conversation_id della chat

    Returns:
        True se rimosso con successo (o nulla da rimuovere).
    """
    _, collection = _get_chroma_collection(need_embeddings=False)
    if collection is None:
        return False
    return _remove_by_chat_id(collection, chat_id)


def _remove_by_chat_id(collection, chat_id: str) -> bool:
    """Rimuove chunk con where filter su chat_id."""
    try:
        existing = collection.get(where={"chat_id": chat_id})
        if existing and existing["ids"]:
            collection.delete(ids=existing["ids"])
        return True
    except Exception as exc:
        print(f"⚠️ Errore rimozione chat {chat_id} da KB: {exc}")
        return False


def delete_conversation_and_kb(chat_id: str) -> Dict[str, Any]:
    """
    v1.15.4 — Elimina una conversazione salvata E i suoi chunk dalla KB Chat.

    Prima si tolgono i chunk, poi il file: se il file sparisse per primo, la
    chat non comparirebbe più nel pannello di gestione e i suoi pezzi
    resterebbero recuperabili dalla ricerca senza modo di toglierli.

    Returns:
        Dict con file_deleted (bool), kb_chunks_removed (int) e kb_ok (bool:
        False se ChromaDB c'è ma la rimozione è fallita).
    """
    removed = 0
    kb_ok = True
    _, collection = _get_chroma_collection(need_embeddings=False)
    if collection is not None:
        try:
            existing = collection.get(where={"chat_id": chat_id})
            removed = len(existing["ids"]) if existing and existing.get("ids") else 0
        except Exception:
            removed = 0
        kb_ok = _remove_by_chat_id(collection, chat_id)
        if not kb_ok:
            removed = 0
    file_deleted = delete_conversation(chat_id)
    return {"file_deleted": file_deleted, "kb_chunks_removed": removed, "kb_ok": kb_ok}


def remove_orphan_chats_from_kb() -> List[str]:
    """
    v1.15.4 — Toglie dalla KB Chat i chunk delle chat che non devono più starci:
    file della conversazione eliminato, oppure includi_in_kb disattivato.

    Returns:
        Lista dei chat_id rimossi.
    """
    _, collection = _get_chroma_collection()
    if collection is None:
        return []
    removed: List[str] = []
    for chat_id in get_chunks_per_chat():
        # Prudente: si decide chat per chat guardando il file, non una lista
        # che in caso d'errore tornerebbe vuota (e svuoterebbe tutta la KB).
        if not get_conversation_filename(chat_id).exists():
            orphan = True
        else:
            data = load_conversation(chat_id)
            # file illeggibile → nel dubbio si tiene
            orphan = data is not None and not get_kb_metadata(data).get("includi_in_kb")
        if orphan and _remove_by_chat_id(collection, chat_id):
            removed.append(chat_id)
    return removed


def get_kb_chat_stats() -> Dict[str, Any]:
    """
    Statistiche della collection chat-KB.

    Returns:
        Dict con total_chunks, total_chats, using_chromadb.
    """
    _, collection = _get_chroma_collection(need_embeddings=False)
    if collection is None:
        return {"total_chunks": 0, "total_chats": 0, "using_chromadb": False}

    try:
        total_chunks = collection.count()
        # Conta chat distinte tramite get + set di chat_id
        all_meta = collection.get(include=["metadatas"])
        chat_ids = set()
        if all_meta and all_meta["metadatas"]:
            for m in all_meta["metadatas"]:
                cid = m.get("chat_id")
                if cid:
                    chat_ids.add(cid)
        return {
            "total_chunks": total_chunks,
            "total_chats": len(chat_ids),
            "using_chromadb": True,
            "embedding_unavailable": embedding_unavailable(),  # v1.16.1
        }
    except Exception as exc:
        print(f"⚠️ Errore stats chat-KB: {exc}")
        return {"total_chunks": 0, "total_chats": 0, "using_chromadb": False}


def get_chunks_per_chat() -> Dict[str, int]:
    """
    Ritorna un dizionario {chat_id: n_chunks} per tutte le chat indicizzate.
    """
    _, collection = _get_chroma_collection(need_embeddings=False)
    if collection is None:
        return {}
    try:
        all_meta = collection.get(include=["metadatas"])
        counts: Dict[str, int] = {}
        if all_meta and all_meta["metadatas"]:
            for m in all_meta["metadatas"]:
                cid = m.get("chat_id", "")
                if cid:
                    counts[cid] = counts.get(cid, 0) + 1
        return counts
    except Exception:
        return {}


def load_chat_kb_meta() -> Dict[str, Any]:
    """Carica il file chat_kb_meta.json con timestamp ultima indicizzazione."""
    try:
        if CHAT_KB_META_FILE.exists():
            with open(CHAT_KB_META_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return {}


def _save_chat_kb_meta(data: Dict[str, Any]):
    """Salva il file chat_kb_meta.json."""
    try:
        CHAT_KB_META_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(CHAT_KB_META_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as exc:
        print(f"⚠️ Errore salvataggio chat_kb_meta.json: {exc}")


def search_chat_kb(
    query: str,
    top_k: int = 5,
    tipo_filter: List[str] | None = None,
) -> List[Dict[str, Any]]:
    """
    Cerca nella collection chat-KB e applica boost per rilevanza.

    Args:
        query: Testo della query
        top_k: Numero massimo risultati
        tipo_filter: Lista tipi da includere (filtro post-processing su CSV).
                     None o [] = nessun filtro.

    Returns:
        Lista di risultati con text, metadata, distance (boosted).
    """
    _, collection = _get_chroma_collection()
    if collection is None:
        return []

    try:
        count = collection.count()
        if count == 0:
            return []

        # Fetch extra results when filtering by tipo (post-processing)
        fetch_k = min(top_k * 3, count) if tipo_filter else min(top_k, count)
        results = collection.query(
            query_texts=[query],
            n_results=fetch_k,
            include=["documents", "metadatas", "distances"],
        )

        if not results or not results["documents"] or not results["documents"][0]:
            return []

        search_results = []
        for i, doc in enumerate(results["documents"][0]):
            meta = results["metadatas"][0][i] if results["metadatas"] else {}
            raw_distance = results["distances"][0][i] if results["distances"] else 1.0
            rilevanza = meta.get("rilevanza", 1)
            boost = RILEVANZA_BOOST.get(rilevanza, 1.0)
            # ChromaDB distance: lower = better. Boost riduce la distanza.
            adjusted_distance = raw_distance / boost
            search_results.append({
                "text": doc,
                "metadata": meta,
                "distance": adjusted_distance,
            })

        # Post-processing: filtro per tipo (CSV contains)
        if tipo_filter:
            filtered = []
            for r in search_results:
                tipo_csv = r["metadata"].get("tipo", "")
                tipo_set = set(t.strip() for t in tipo_csv.split(",") if t.strip())
                if tipo_set & set(tipo_filter):
                    filtered.append(r)
            search_results = filtered

        # Ri-ordina per distanza boosted (crescente = migliore)
        search_results.sort(key=lambda r: r["distance"])
        return search_results[:top_k]

    except Exception as exc:
        print(f"❌ Errore ricerca chat-KB: {exc}")
        return []


def reindex_all_chat_kb(progress_callback=None) -> Dict[str, int]:
    """
    Re-indicizza tutte le chat con includi_in_kb=True.
    Usato dal pulsante manuale nella sidebar.

    Args:
        progress_callback: Opzionale callback(status: str, progress: float)

    Returns:
        Dict con chats_indexed, total_chunks e orphans_removed (v1.15.4).
    """
    # v1.16.1 — senza il modello degli embedding non si indicizza e non si
    # toglie niente: la KB Chat resta com'è
    _unavailable = embedding_unavailable()
    if _unavailable:
        return {"chats_indexed": 0, "total_chunks": 0, "orphans_removed": 0,
                "embedding_unavailable": _unavailable}

    # v1.15.4 — prima via le chat orfane (eliminate o non più flaggate)
    orphans = remove_orphan_chats_from_kb()

    # Lista tutte le conversazioni salvate
    conversations = list_saved_conversations()
    kb_conversations = [
        c for c in conversations
        if c.get("kb_metadata", {}).get("includi_in_kb")
    ]

    total = len(kb_conversations)
    chats_indexed = 0
    total_chunks = 0

    if progress_callback:
        progress_callback(
            f"📚 Trovate {total} chat da indicizzare...",
            0.05 if total > 0 else 1.0,
        )

    for i, conv_info in enumerate(kb_conversations):
        chat_id = conv_info["id"]
        chat_data = load_conversation(chat_id)
        if not chat_data:
            continue

        n_chunks = index_chat_to_kb(chat_data)
        if n_chunks > 0:
            chats_indexed += 1
            total_chunks += n_chunks

        if progress_callback:
            progress_callback(
                f"📚 Chat {i + 1}/{total} — {total_chunks} chunk",
                (i + 1) / total if total > 0 else 1.0,
            )

    if progress_callback:
        progress_callback(
            f"✅ Indicizzate {chats_indexed} chat, {total_chunks} chunk totali",
            1.0,
        )

    # Salva metadati indicizzazione
    _save_chat_kb_meta({
        "last_indexed": datetime.now().isoformat(),
        "chats_indexed": chats_indexed,
        "total_chunks": total_chunks,
    })

    return {
        "chats_indexed": chats_indexed,
        "total_chunks": total_chunks,
        "orphans_removed": len(orphans),
    }
