# rag/vector_store.py
# DeepAiUG v1.15.0 - Vector Store per RAG (embedding multilingua)
# ============================================================================

import time
from pathlib import Path
from typing import List, Dict, Any, Optional, Callable

from .models import Chunk
from .embeddings import (
    get_embedding_function,
    get_embeddings_helper,
    get_active_model_tag,
    embedding_unavailable,
    format_remaining,
)
from . import index_info
from config import KNOWLEDGE_BASE_DIR, DEFAULT_TOP_K_RESULTS

# v1.16.3 — gli embedding si calcolano a blocchi piccoli, così la barra avanza
# a ogni blocco. 32 è il blocco che sentence-transformers usa già al suo
# interno: con i chunk ordinati per lunghezza (come fa lui) il tempo totale
# resta quello del blocco unico da 500 (misurato su Ferrolago: 31,8 s contro
# 30-31 s; in ordine di documento sarebbero 38 s, per il riempimento).
EMBED_BATCH_SIZE = 32
COLLECTION_NAME = "wiki_knowledge_base"
# v1.16.3 — per un indice fatto prima della 1.16.3 i documenti si contano una
# volta dai metadati dei chunk, a pagine di questa misura
_LEGACY_SCAN_PAGE = 5000


class SimpleVectorStore:
    """
    Vector store semplificato con ChromaDB e fallback in memoria.
    
    Usa ChromaDB se disponibile per persistenza e ricerca semantica,
    altrimenti fallback a ricerca keyword-based in memoria.
    
    Attributes:
        persist_path: Percorso per persistenza ChromaDB
        use_chromadb: Se True, usa ChromaDB
        collection: Collezione ChromaDB
        chunks: Lista chunks (fallback in memoria)
    """
    
    def __init__(self, persist_path: str = None):
        """
        Inizializza il vector store.
        
        Args:
            persist_path: Percorso per persistenza (default: knowledge_base/vectorstore)
        """
        self.persist_path = persist_path or str(KNOWLEDGE_BASE_DIR / "vectorstore")
        self.chunks: List[Chunk] = []
        self.embeddings: List[List[float]] = []
        self.use_chromadb = False
        self.collection = None
        self.client = None
        # v1.16.1 — il messaggio se il modello degli embedding non si carica:
        # allora la KB non si usa e non si tocca (niente altro embedding)
        self.embedding_error: Optional[str] = None
        # v1.16.3 — i dati dell'indice quando ChromaDB non c'è (store in memoria)
        self._memory_index_info: Dict[str, Any] = {}
        self._init_store()
    
    def _init_store(self):
        """
        Inizializza ChromaDB se disponibile.

        v1.15.0 — usa embedding_function multilingua (e5-small) e gestisce
        la migrazione automatica delle collection costruite con un modello
        di embedding diverso (ricreazione → re-indicizzazione richiesta).
        """
        try:
            import chromadb

            # Crea directory se non esiste
            Path(self.persist_path).mkdir(parents=True, exist_ok=True)

            # v1.16.1 — senza il modello configurato non si apre né si
            # ricrea niente: la collection sul disco resta com'è
            self.embedding_error = embedding_unavailable()
            if self.embedding_error:
                self.use_chromadb = False
                self.collection = None
                return

            self.client = chromadb.PersistentClient(path=self.persist_path)

            embedding_fn = get_embedding_function()
            active_tag = get_active_model_tag()

            # Migrazione: se la collection esistente è stata costruita con un
            # modello diverso (o nessuno tracciato = collection legacy
            # pre-v1.15.0, presumibilmente MiniLM-L6 inglese), ricreala —
            # i vettori sarebbero in spazi vettoriali diversi e il retrieval
            # restituirebbe risultati casuali.
            try:
                existing = self.client.get_collection(name=COLLECTION_NAME)
                stored_tag = (existing.metadata or {}).get("embedding_model")
                if stored_tag != active_tag:
                    legacy_label = stored_tag or "<legacy/sconosciuto>"
                    print(
                        f"⚠️ Embedding model cambiato ({legacy_label} → {active_tag}). "
                        f"Reset collection '{COLLECTION_NAME}' — re-indicizzazione richiesta."
                    )
                    self.client.delete_collection(COLLECTION_NAME)
            except Exception:
                # Collection non esistente: ok, verrà creata sotto
                pass

            collection_kwargs = {
                "name": COLLECTION_NAME,
                "metadata": {
                    "description": "Knowledge Base for Wiki RAG",
                    "embedding_model": active_tag,
                },
            }
            if embedding_fn is not None:
                collection_kwargs["embedding_function"] = embedding_fn

            self.collection = self.client.get_or_create_collection(**collection_kwargs)
            self.use_chromadb = True

        except ImportError:
            print("⚠️ ChromaDB non installato. Usando store in memoria. "
                  "Installa con: pip install chromadb")
            self.use_chromadb = False

        except Exception as e:
            print(f"⚠️ Errore inizializzazione ChromaDB: {e}. "
                  "Usando store in memoria.")
            self.use_chromadb = False
    
    def ready(self) -> bool:
        """v1.16.1 — True se si può usare la KB; se il modello non c'era,
        riprova ad aprirla (il modello può essere tornato)."""
        if self.embedding_error:
            self._init_store()
        return not self.embedding_error

    def add_chunks(
        self,
        chunks: List[Chunk],
        embeddings: List[List[float]] = None,
        progress_callback: Callable = None
    ) -> int:
        """
        Aggiunge chunks al vector store a blocchi piccoli, con la barra che
        avanza a ogni blocco.

        Args:
            chunks: Lista di Chunk da aggiungere
            embeddings: Embeddings pre-calcolati (opzionale)
            progress_callback: Callback(status: str, progress: float) per aggiornamenti

        Returns:
            Il numero dei chunk aggiunti (v1.16.3): se è meno di len(chunks)
            qualcosa è andato storto e l'indice è incompleto.
        """
        if not chunks:
            return 0
        if not self.ready():
            print(f"⚠️ Indicizzazione non fatta: {self.embedding_error}")
            return 0

        if self.use_chromadb and self.collection:
            total = len(chunks)
            done = 0
            try:
                helper = get_embeddings_helper()  # None se st non disponibile

                # v1.16.3 — dal più lungo al più corto: in un blocco stanno
                # chunk di lunghezza simile e il modello non perde tempo a
                # riempire i corti fino alla misura del più lungo
                order = sorted(range(total), key=lambda i: len(chunks[i].text), reverse=True)
                total_chars = sum(len(c.text) for c in chunks) or 1
                done_chars = 0
                started = time.monotonic()

                for start in range(0, total, EMBED_BATCH_SIZE):
                    indexes = order[start:start + EMBED_BATCH_SIZE]
                    batch = [chunks[i] for i in indexes]

                    ids = [chunk.id for chunk in batch]
                    documents = [chunk.text for chunk in batch]
                    metadatas = [chunk.to_dict() for chunk in batch]

                    # Determina gli embedding del blocco:
                    # 1. Espliciti (passati dal chiamante) → usa quelli
                    # 2. Helper multilingua disponibile → pre-computa con prefix "passage:"
                    # 3. Altrimenti → ChromaDB userà la sua embedding_function
                    if embeddings:
                        batch_emb = [embeddings[i] for i in indexes]
                    elif helper is not None:
                        batch_emb = helper.encode_passages(documents)
                    else:
                        batch_emb = None

                    add_kwargs = {
                        "ids": ids,
                        "documents": documents,
                        "metadatas": metadatas,
                    }
                    if batch_emb is not None:
                        add_kwargs["embeddings"] = batch_emb

                    self.collection.add(**add_kwargs)
                    done += len(batch)
                    done_chars += sum(len(d) for d in documents)

                    if progress_callback:
                        status = f"🧮 Embedding: {done}/{total} chunk"
                        if done < total:
                            # il tempo che manca, dai blocchi già fatti
                            elapsed = time.monotonic() - started
                            remaining = elapsed / max(done_chars, 1) * (total_chars - done_chars)
                            status += f" · mancano {format_remaining(remaining)}"
                        progress_callback(status, done / total)

            except Exception as e:
                print(f"❌ Errore aggiunta a ChromaDB: {e}")
            return done
        else:
            # Fallback: store in memoria
            self.chunks.extend(chunks)
            return len(chunks)

    # ------------------------------------------------------------------
    # v1.16.3 — che cosa c'è nell'indice (vedi rag/index_info.py)
    # ------------------------------------------------------------------

    def _base_metadata(self) -> Dict[str, Any]:
        return {
            "description": "Knowledge Base for Wiki RAG",
            "embedding_model": get_active_model_tag(),
        }

    def set_index_info(self, info: Dict[str, Any]) -> bool:
        """
        Registra i dati dell'indice nei metadati della raccolta. Stanno con la
        raccolta: quando si svuota o si ricrea, spariscono con lei.
        """
        if not self.ready():
            return False
        if self.use_chromadb and self.collection:
            try:
                self.collection.modify(
                    metadata={**self._base_metadata(), **index_info.to_metadata(info)}
                )
                return True
            except Exception as e:
                print(f"⚠️ Dati dell'indice non registrati: {e}")
                return False
        self._memory_index_info = {k: v for k, v in info.items() if v is not None}
        return True

    def get_index_info(self) -> Dict[str, Any]:
        """
        I dati dell'indice. Non legge i chunk: solo i metadati della raccolta.

        Per un indice costruito prima della 1.16.3 (chunk presenti, nessun
        dato) il numero dei documenti si ricava UNA volta dai «source»
        distinti dei chunk e si registra; il resto resta non registrato.
        """
        if not self.ready():
            return {}
        if not (self.use_chromadb and self.collection):
            return dict(self._memory_index_info)
        try:
            info = index_info.from_metadata(self.collection.metadata)
            if "documents" not in info and self.collection.count() > 0:
                info["documents"] = self._count_legacy_documents()
                self.collection.modify(
                    metadata={**(self.collection.metadata or self._base_metadata()),
                              **index_info.to_metadata(info)}
                )
            return info
        except Exception as e:
            print(f"⚠️ Dati dell'indice non leggibili: {e}")
            return {}

    def _count_legacy_documents(self) -> int:
        """I «source» distinti nei metadati dei chunk, letti a pagine."""
        sources = set()
        offset = 0
        while True:
            page = self.collection.get(
                include=["metadatas"], limit=_LEGACY_SCAN_PAGE, offset=offset
            )
            metadatas = page.get("metadatas") or []
            if not metadatas:
                break
            sources.update((m or {}).get("source") for m in metadatas)
            offset += len(metadatas)
            if len(metadatas) < _LEGACY_SCAN_PAGE:
                break
        sources.discard(None)
        return len(sources)

    def search(
        self, 
        query: str, 
        top_k: int = DEFAULT_TOP_K_RESULTS
    ) -> List[Dict[str, Any]]:
        """
        Cerca chunks simili alla query.
        
        Args:
            query: Testo della query
            top_k: Numero massimo di risultati
            
        Returns:
            Lista di risultati con text, metadata, distance
        """
        if not self.ready():
            return []  # v1.16.1 — la KB non si usa: la chat prosegue senza
        if self.use_chromadb and self.collection:
            try:
                results = self.collection.query(
                    query_texts=[query],
                    n_results=top_k,
                    include=["documents", "metadatas", "distances"]
                )
                
                search_results = []
                if results and results["documents"] and results["documents"][0]:
                    for i, doc in enumerate(results["documents"][0]):
                        search_results.append({
                            "text": doc,
                            "metadata": results["metadatas"][0][i] if results["metadatas"] else {},
                            "distance": results["distances"][0][i] if results["distances"] else 0,
                        })
                return search_results
                
            except Exception as e:
                print(f"❌ Errore ricerca ChromaDB: {e}")
                return []
        else:
            # Fallback: ricerca semplice basata su keyword
            return self._simple_search(query, top_k)
    
    def _simple_search(
        self, 
        query: str, 
        top_k: int
    ) -> List[Dict[str, Any]]:
        """
        Ricerca semplice senza embeddings (fallback).
        
        Usa matching keyword-based: conta le occorrenze dei termini
        della query in ogni chunk.
        
        Args:
            query: Testo della query
            top_k: Numero massimo di risultati
            
        Returns:
            Lista di risultati ordinati per rilevanza
        """
        query_terms = query.lower().split()
        scored_chunks = []
        
        for chunk in self.chunks:
            # Conta occorrenze dei termini
            score = sum(1 for term in query_terms if term in chunk.text.lower())
            if score > 0:
                scored_chunks.append((chunk, score))
        
        # Ordina per score decrescente
        scored_chunks.sort(key=lambda x: x[1], reverse=True)
        
        return [
            {
                "text": chunk.text,
                "metadata": chunk.to_dict(),
                "distance": 1.0 / (score + 1)  # Converti score in "distanza"
            }
            for chunk, score in scored_chunks[:top_k]
        ]
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Ritorna statistiche del vector store.
        
        Returns:
            Dizionario con chunk_count, using_chromadb, persist_path
        """
        if not self.ready():
            return {
                "chunk_count": 0,
                "using_chromadb": False,
                "persist_path": self.persist_path,
                "embedding_model": None,
                "embedding_unavailable": self.embedding_error,  # v1.16.1
            }
        if self.use_chromadb and self.collection:
            try:
                count = self.collection.count()
                stored_meta = self.collection.metadata or {}
                return {
                    "chunk_count": count,
                    "using_chromadb": True,
                    "persist_path": self.persist_path,
                    "embedding_model": stored_meta.get("embedding_model"),
                }
            except:
                pass

        return {
            "chunk_count": len(self.chunks),
            "using_chromadb": False,
            "persist_path": None,
            "embedding_model": None,
        }
    
    def clear(self):
        """Svuota il vector store, preservando embedding_function e metadata."""
        if not self.ready():
            return  # v1.16.1 — senza il modello non si tocca niente
        if self.use_chromadb and self.collection:
            try:
                self.client.delete_collection(COLLECTION_NAME)

                embedding_fn = get_embedding_function()
                active_tag = get_active_model_tag()

                collection_kwargs = {
                    "name": COLLECTION_NAME,
                    "metadata": {
                        "description": "Knowledge Base for Wiki RAG",
                        "embedding_model": active_tag,
                    },
                }
                if embedding_fn is not None:
                    collection_kwargs["embedding_function"] = embedding_fn

                self.collection = self.client.get_or_create_collection(**collection_kwargs)
            except Exception as e:
                print(f"❌ Errore clear ChromaDB: {e}")

        self.chunks = []
        self.embeddings = []
        self._memory_index_info = {}
    
    def is_empty(self) -> bool:
        """Verifica se il vector store è vuoto."""
        stats = self.get_stats()
        return stats.get("chunk_count", 0) == 0
