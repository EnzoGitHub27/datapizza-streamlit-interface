# rag/models.py
# DeepAiUG v1.4.0 - Modelli dati RAG
# ============================================================================

from pathlib import Path
from typing import Dict, Any
import hashlib

# v1.17.0 — i dati per file che LocalFolderAdapter mette nei metadati del
# documento e che finiscono in ogni suo chunk
FILE_FIELDS = ("rel_path", "file_size", "file_mtime_ns", "file_hash")
# v1.18.0 — in più, quanti chunk ha il file: se nell'indice ce ne sono di meno
# (una scrittura interrotta a metà) il file si riconosce come incompleto e
# «Aggiorna» lo rifà. Lo scrive il chunker dopo aver tagliato il documento.
FILE_CHUNKS_FIELD = "file_chunks"


def file_fingerprint(file_path) -> str:
    """
    L'impronta del contenuto di un file: BLAKE2b a 128 bit dei suoi byte, in
    esadecimale (32 caratteri). Non dipende dalla data né dal nome: un file
    toccato senza cambiarlo ha la stessa impronta.
    """
    digest = hashlib.blake2b(digest_size=16)
    with open(file_path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


class Document:
    """
    Rappresenta un documento caricato nella Knowledge Base.
    
    Attributes:
        path: Percorso del file sorgente
        content: Contenuto testuale del documento
        metadata: Metadati aggiuntivi (source, filename, extension, etc.)
    """
    
    def __init__(
        self, 
        path: str, 
        content: str, 
        metadata: Dict[str, Any] = None
    ):
        self.path = path
        self.content = content
        self.metadata = metadata or {}
        
        # Auto-populate metadata base
        self.metadata["source"] = path
        self.metadata["filename"] = Path(path).name
        self.metadata["extension"] = Path(path).suffix.lower()
    
    def __repr__(self):
        return f"Document({self.metadata.get('filename', 'unknown')})"
    
    def __len__(self):
        return len(self.content)
    
    def to_dict(self) -> Dict[str, Any]:
        """Converte il documento in dizionario."""
        return {
            "path": self.path,
            "content": self.content,
            "metadata": self.metadata,
        }


class Chunk:
    """
    Rappresenta un chunk di testo estratto da un documento.
    
    Usato per la suddivisione dei documenti in parti più piccole
    per l'indicizzazione nel vector store.
    
    Attributes:
        text: Testo del chunk
        document: Documento di origine
        chunk_index: Indice del chunk nel documento
        start_char: Posizione iniziale nel documento originale
        end_char: Posizione finale nel documento originale
        id: ID univoco generato automaticamente
    """
    
    def __init__(
        self, 
        text: str, 
        document: Document, 
        chunk_index: int, 
        start_char: int, 
        end_char: int
    ):
        self.text = text
        self.document = document
        self.chunk_index = chunk_index
        self.start_char = start_char
        self.end_char = end_char
        self.id = self._generate_id()
    
    def _generate_id(self) -> str:
        """
        Genera l'ID del chunk.

        v1.18.0 — per cartelle e vault viene dal percorso RELATIVO alla
        sorgente e dal numero del chunk: non dipende dal posto in cui sta la
        cartella né dal testo. Fino alla 1.17.0 veniva dal percorso assoluto,
        dal numero e dai primi 50 caratteri: quegli ID restano validi negli
        indici già fatti, perché i chunk di un file si tolgono per rel_path e
        non per ID (i due tipi convivono senza doppioni). Per le altre
        sorgenti (wiki, chat) l'ID resta quello di prima.
        """
        rel_path = self.document.metadata.get("rel_path")
        if rel_path:
            return hashlib.md5(f"rel\n{rel_path}\n{self.chunk_index}".encode()).hexdigest()
        content = f"{self.document.path}_{self.chunk_index}_{self.text[:50]}"
        return hashlib.md5(content.encode()).hexdigest()
    
    def to_dict(self) -> Dict[str, Any]:
        """Converte il chunk in dizionario per storage."""
        data = {
            "id": self.id,
            "text": self.text,
            "source": self.document.path,
            "filename": self.document.metadata.get("filename"),
            "chunk_index": self.chunk_index,
            "start_char": self.start_char,
            "end_char": self.end_char,
        }
        # v1.17.0 — i dati del file, in ogni chunk di cartelle e vault: il
        # percorso relativo alla sorgente, la dimensione, la data di modifica
        # e l'impronta del contenuto. Serviranno a ricalcolare solo i file
        # cambiati (giro 13) senza rifare l'indice. «source» resta com'è.
        for key in FILE_FIELDS + (FILE_CHUNKS_FIELD,):
            value = self.document.metadata.get(key)
            if value is not None:
                data[key] = value
        return data
    
    def __repr__(self):
        return f"Chunk({self.document.metadata.get('filename')}[{self.chunk_index}])"
    
    def __len__(self):
        return len(self.text)
