# rag/manager.py
# DeepAiUG v1.17.0 - Knowledge Base Manager: un indice per sorgente
# ============================================================================

import time
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple, Callable

from .models import Document, Chunk
from .adapters import WikiAdapter
from .chunker import TextChunker
from .vector_store import SimpleVectorStore
from .embeddings import get_embeddings_helper, get_default_seconds_per_chunk
from . import index_info
from config import DEFAULT_TOP_K_RESULTS


class KnowledgeBaseManager:
    """
    Gestisce l'intera knowledge base: adapter, chunking, indicizzazione e ricerca.
    
    Orchestrazione:
    1. Adapter carica documenti dalla sorgente
    2. Chunker divide i documenti in chunks
    3. VectorStore indicizza i chunks
    4. Search trova chunks rilevanti per una query
    
    Attributes:
        adapter: WikiAdapter per caricare documenti
        chunker: TextChunker per dividere documenti
        vector_store: SimpleVectorStore per indicizzazione
        documents: Lista documenti caricati
        chunks: Lista chunks creati
        last_indexed: Timestamp ultima indicizzazione
    """
    
    def __init__(self):
        self.adapter: Optional[WikiAdapter] = None
        self.chunker = TextChunker()
        self.vector_store = SimpleVectorStore()
        self.documents: List[Document] = []
        self.chunks: List[Chunk] = []
        self.last_indexed: Optional[str] = None
    
    def set_adapter(self, adapter: WikiAdapter):
        """
        Imposta l'adapter da usare per caricare documenti.
        
        Args:
            adapter: WikiAdapter configurato
        """
        self.adapter = adapter
    
    def set_chunker(self, chunker: TextChunker):
        """
        Imposta il chunker da usare.
        
        Args:
            chunker: TextChunker configurato
        """
        self.chunker = chunker
    
    def index_documents(
        self,
        progress_callback: Callable[[str, float], None] = None,
        plan_callback: Callable[[int, int, float], None] = None,
    ) -> bool:
        """
        Indicizza tutti i documenti dalla sorgente.

        Processo:
        1. Carica documenti via adapter
        2. Divide in chunks via chunker
        3. Indicizza in vector_store, a blocchi piccoli
        4. Registra con l'indice di che cosa è fatto (v1.16.3)

        Args:
            progress_callback: Funzione (status_text, progress_fraction) per UI
            plan_callback: Funzione (documenti, chunk, secondi_stimati), chiamata
                una volta dopo il taglio in chunk e prima degli embedding (v1.16.3)

        Returns:
            True se indicizzazione completata con successo
        """
        if not self.adapter:
            print("❌ Nessun adapter configurato")
            return False

        # v1.16.1 — senza il modello degli embedding non si indicizza e la KB
        # vecchia non si svuota
        if not self.vector_store.ready():
            print(f"⚠️ {self.vector_store.embedding_error}")
            return False

        # 1. Carica documenti (leggere e tagliare costa poco: quasi tutto il
        #    tempo è negli embedding, e la barra è quasi tutta per loro)
        if progress_callback:
            progress_callback("📂 Caricamento documenti...", 0.01)

        self.documents = self.adapter.load_documents()

        if not self.documents:
            print("⚠️ Nessun documento trovato")
            return False

        if progress_callback:
            progress_callback(f"📄 Trovati {len(self.documents)} documenti", 0.03)

        # 2. Chunking
        self.chunks = self.chunker.chunk_documents(self.documents)

        # v1.17.0 — ogni sorgente ha il suo indice: il nome della raccolta
        # viene dal tipo e dalla chiave della sorgente
        fields = index_info.adapter_fields(self.adapter)
        name = index_info.collection_name(fields["source_type"], fields["key"])
        previous = self.find_index(fields["source_type"], fields["key"])

        # v1.16.3 — la stima dai chunk, tarata sull'ultima indicizzazione
        # registrata: quella di questa sorgente se c'è, altrimenti dell'indice in uso
        estimate = len(self.chunks) * index_info.seconds_per_chunk(
            (previous or {}).get("info") or self.vector_store.get_index_info(),
            self.chunker.chunk_size,
            default=get_default_seconds_per_chunk(),
        )
        if plan_callback:
            plan_callback(len(self.documents), len(self.chunks), estimate)
        if progress_callback:
            progress_callback(f"📦 Creati {len(self.chunks)} chunks", 0.05)

        # 3. Indicizzazione. v1.17.0 — in una raccolta provvisoria: l'indice
        #    che c'è già (di questa sorgente) resta com'è finché il nuovo non
        #    è completo, e gli indici delle altre sorgenti non si toccano.
        #    Fino alla 1.16.3 qui si svuotava la raccolta prima di avere i
        #    chunk nuovi.
        provisional = None
        if self.vector_store.use_chromadb:
            provisional = self.vector_store.begin_index(name)
            if provisional is None:
                return False
        else:
            self.vector_store.clear()  # store in memoria: un indice solo

        # Callback interno: il progresso degli embedding nel range 0.05 → 1.0
        def _batch_cb(status: str, frac: float):
            if progress_callback:
                progress_callback(status, 0.05 + frac * 0.95)

        started = time.monotonic()
        added = self.vector_store.add_chunks(
            self.chunks, progress_callback=_batch_cb, collection=provisional
        )
        seconds = time.monotonic() - started

        if added < len(self.chunks):
            # v1.16.3 — indice incompleto: non si registra come buono.
            # v1.17.0 — e la provvisoria si butta: l'indice vecchio è intatto
            print(f"❌ Indicizzazione incompleta: {added} chunk su {len(self.chunks)}")
            if provisional is not None:
                self.vector_store.abort_index(provisional)
            return False

        # 4. Che cosa c'è nell'indice, scritto con l'indice
        over_limit, token_limit = self._count_over_limit()
        # v1.17.0 — con i microsecondi: gli indici si elencano dal più recente
        self.last_indexed = datetime.now().isoformat(timespec="microseconds")
        info = {
            **fields,
            "documents": len(self.documents),
            "chunks": len(self.chunks),
            "chunk_size": int(self.chunker.chunk_size),
            "chunk_overlap": int(self.chunker.chunk_overlap),
            "at": self.last_indexed,
            "over_limit": over_limit,
            "token_limit": token_limit,
            "seconds": round(seconds, 1),
        }
        if provisional is not None:
            replaces = [previous["name"]] if previous and previous["name"] != name else []
            if not self.vector_store.commit_index(provisional, name, info, replaces=replaces):
                return False
        else:
            self.vector_store.set_index_info(info)

        if progress_callback:
            progress_callback("✅ Indicizzazione completata!", 1.0)

        return True

    # ------------------------------------------------------------------
    # v1.17.0 — gli indici: l'elenco, quello in uso, cancellare
    # ------------------------------------------------------------------

    def list_indexes(self) -> List[Dict[str, Any]]:
        """Gli indici già fatti, dal più recente (vedi SimpleVectorStore.list_indexes)."""
        return self.vector_store.list_indexes()

    def active_index(self) -> Optional[Dict[str, Any]]:
        """La voce dell'indice in uso, o None."""
        self.vector_store.check_active()
        return self.vector_store.active_entry()

    def use_index(self, name: str) -> bool:
        """Mette in uso un indice: da qui in poi si cerca lì."""
        return self.vector_store.use_index(name)

    def find_index(self, source_type: str, key: str) -> Optional[Dict[str, Any]]:
        """L'indice di una sorgente (anche la raccolta adottata di prima della 1.17.0), o None."""
        return index_info.find_entry(self.list_indexes(), source_type, key)

    def find_folder_index(self, folder_path: str) -> Optional[Dict[str, Any]]:
        """L'indice di una cartella o di un vault, o None."""
        return self.find_index("local", index_info.source_key("local", folder_path))

    def delete_index(self, name: str) -> bool:
        """Cancella un indice, e solo quello."""
        if name == self.vector_store.active_name:
            self.documents, self.chunks, self.last_indexed = [], [], None
        return self.vector_store.delete_index(name)

    def _count_over_limit(self) -> Tuple[Optional[int], Optional[int]]:
        """
        v1.16.3 — (chunk oltre la lunghezza massima dell'embedder, la lunghezza
        massima), con il tokenizer del modello già caricato. (None, None) se
        non si può contare: allora non si registra niente, non zero.
        """
        try:
            helper = get_embeddings_helper()
            return helper.count_over_limit([c.text for c in self.chunks])
        except Exception as e:  # noqa: BLE001 - il conto è un'informazione in più
            print(f"⚠️ Chunk oltre il limite dell'embedder non contati: {e}")
            return None, None

    def search(
        self, 
        query: str, 
        top_k: int = DEFAULT_TOP_K_RESULTS
    ) -> List[Dict[str, Any]]:
        """
        Cerca nella knowledge base.
        
        Args:
            query: Testo della query
            top_k: Numero massimo di risultati
            
        Returns:
            Lista di risultati dal vector store
        """
        return self.vector_store.search(query, top_k)
    
    def get_context_for_prompt(
        self, 
        query: str, 
        top_k: int = DEFAULT_TOP_K_RESULTS
    ) -> Tuple[str, List[str]]:
        """
        Genera contesto da inserire nel prompt LLM.
        
        Cerca i documenti più rilevanti e li formatta per l'iniezione
        nel prompt del modello.
        
        Args:
            query: Domanda dell'utente
            top_k: Numero documenti da includere
            
        Returns:
            Tupla (context_text, list_of_sources)
        """
        results = self.search(query, top_k)
        
        if not results:
            return "", []
        
        context_parts = []
        sources = []
        
        for i, result in enumerate(results, 1):
            text = result.get("text", "")
            metadata = result.get("metadata", {})
            source = metadata.get("filename", metadata.get("source", "Unknown"))
            
            context_parts.append(f"[Documento {i}: {source}]\n{text}")
            if source not in sources:
                sources.append(source)
        
        context_text = "\n\n---\n\n".join(context_parts)
        
        return context_text, sources
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Ritorna statistiche della knowledge base.

        v1.16.3 — il numero dei documenti viene dai dati registrati con
        l'indice, non dalla lista in memoria: dopo un riavvio la lista è vuota
        ma l'indice su disco c'è, e non si deve leggere «0 documenti».

        Returns:
            Dizionario con document_count, chunk_count, index (i dati
            registrati con l'indice, vedi rag/index_info.py), etc.
        """
        vs_stats = self.vector_store.get_stats()
        chunk_count = vs_stats.get("chunk_count", len(self.chunks))
        info = self.vector_store.get_index_info() if chunk_count else {}
        # la lista in memoria è dell'ultima sorgente indicizzata in questa
        # sessione, che può non essere l'indice in uso: vale solo senza ChromaDB
        in_memory = 0 if vs_stats.get("using_chromadb") else len(self.documents)

        return {
            "document_count": int(info.get("documents", in_memory)) if chunk_count else 0,
            "chunk_count": chunk_count,
            "total_chars": sum(len(d.content) for d in self.documents),
            "using_chromadb": vs_stats.get("using_chromadb", False),
            "last_indexed": info.get("at") or (self.last_indexed if chunk_count else None),
            "index_name": vs_stats.get("index_name"),   # v1.17.0 — la raccolta in uso
            "stale": bool(vs_stats.get("stale")),       # v1.17.0 — indice «da rifare»
            "persist_path": vs_stats.get("persist_path"),
            "embedding_model": vs_stats.get("embedding_model"),
            "embedding_unavailable": vs_stats.get("embedding_unavailable"),  # v1.16.1
            "index": info,  # v1.16.3
        }

    def is_indexed(self) -> bool:
        """
        Verifica se la knowledge base è indicizzata.
        
        Returns:
            True se ci sono chunks indicizzati
        """
        stats = self.get_stats()
        return stats.get("chunk_count", 0) > 0
    
    def clear(self):
        """Cancella l'indice in uso (v1.17.0: solo quello)."""
        self.documents = []
        self.chunks = []
        self.vector_store.clear()
        self.last_indexed = None
