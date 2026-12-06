# rag/manager.py
# DeepAiUG v1.4.0 - Knowledge Base Manager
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

        # v1.16.3 — la stima dai chunk, tarata sull'ultima indicizzazione
        # registrata (letta prima di svuotare la raccolta)
        estimate = len(self.chunks) * index_info.seconds_per_chunk(
            self.vector_store.get_index_info(),
            self.chunker.chunk_size,
            default=get_default_seconds_per_chunk(),
        )
        if plan_callback:
            plan_callback(len(self.documents), len(self.chunks), estimate)
        if progress_callback:
            progress_callback(f"📦 Creati {len(self.chunks)} chunks", 0.05)

        # 3. Indicizzazione
        self.vector_store.clear()

        # Callback interno: il progresso degli embedding nel range 0.05 → 1.0
        def _batch_cb(status: str, frac: float):
            if progress_callback:
                progress_callback(status, 0.05 + frac * 0.95)

        started = time.monotonic()
        added = self.vector_store.add_chunks(self.chunks, progress_callback=_batch_cb)
        seconds = time.monotonic() - started

        if added < len(self.chunks):
            # v1.16.3 — indice incompleto: non si registra come buono
            print(f"❌ Indicizzazione incompleta: {added} chunk su {len(self.chunks)}")
            return False

        # 4. Che cosa c'è nell'indice, scritto con l'indice
        source_type, source = index_info.describe_adapter(self.adapter)
        over_limit, token_limit = self._count_over_limit()
        self.last_indexed = datetime.now().isoformat(timespec="seconds")
        self.vector_store.set_index_info({
            "source": source,
            "source_type": source_type,
            "documents": len(self.documents),
            "chunks": len(self.chunks),
            "chunk_size": int(self.chunker.chunk_size),
            "chunk_overlap": int(self.chunker.chunk_overlap),
            "at": self.last_indexed,
            "over_limit": over_limit,
            "token_limit": token_limit,
            "seconds": round(seconds, 1),
        })

        if progress_callback:
            progress_callback("✅ Indicizzazione completata!", 1.0)

        return True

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

        return {
            "document_count": int(info.get("documents", len(self.documents))) if chunk_count else 0,
            "chunk_count": chunk_count,
            "total_chars": sum(len(d.content) for d in self.documents),
            "using_chromadb": vs_stats.get("using_chromadb", False),
            "last_indexed": info.get("at") or self.last_indexed,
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
        """Svuota completamente la knowledge base."""
        self.documents = []
        self.chunks = []
        self.vector_store.clear()
        self.last_indexed = None
