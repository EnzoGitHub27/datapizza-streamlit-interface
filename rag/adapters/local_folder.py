# rag/adapters/local_folder.py
# DeepAiUG v1.4.0 - Adapter per cartelle locali
# ============================================================================

from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional

from .base import WikiAdapter
from ..models import Document, file_fingerprint

# v1.19.1 — perché un PDF non è entrato nell'indice
PDF_NO_TEXT = "no_text"        # si apre e ha pagine, ma il testo estratto è vuoto: una scansione
PDF_UNREADABLE = "unreadable"  # pypdf non lo legge: rovinato, protetto, senza pagine


class LocalFolderAdapter(WikiAdapter):
    """
    Adapter per cartelle locali con file Markdown, TXT, HTML, PDF.
    
    Supporta:
    - File .md (Markdown)
    - File .txt (Testo puro)
    - File .html/.htm (HTML - richiede beautifulsoup4)
    - File .pdf (PDF - richiede pypdf)
    
    Attributes:
        folder_path: Percorso della cartella da scansionare
        extensions: Lista estensioni da includere
        recursive: Se True, cerca anche nelle sottocartelle
    """
    
    name = "Cartella Locale"
    description = "Legge documenti da una cartella locale"
    
    def __init__(self, config: Dict[str, Any] = None):
        super().__init__(config)
        self.folder_path = config.get("folder_path", "") if config else ""
        self.extensions = config.get("extensions", [".md", ".txt", ".html"]) if config else [".md", ".txt", ".html"]
        self.recursive = config.get("recursive", True) if config else True
        # v1.16.1 — le esclusioni dei vault (.obsidian/, templates/, .trash/,
        # logseq/bak/...) valgono anche qui, non solo nel conteggio del pannello
        # v1.19.0 — un elenco dato (anche vuoto) è l'elenco che vale, così
        # com'è; None vuol dire «quelle di serie del tipo di vault riconosciuto»
        given = config.get("exclude_patterns") if config else None
        self.exclude_patterns = None if given is None else list(given)
        # v1.19.1 — i PDF letti che non hanno dato un documento:
        # {percorso relativo: PDF_NO_TEXT | PDF_UNREADABLE}. Si riempie mentre
        # si caricano i file; chi indicizza lo legge per dirlo nel pannello.
        self.pdf_problems: Dict[str, str] = {}
    
    def connect(self) -> bool:
        """
        Verifica che la cartella esista e sia accessibile.
        
        Returns:
            True se la cartella esiste ed è una directory
        """
        if not self.folder_path:
            return False
        path = Path(self.folder_path)
        return path.exists() and path.is_dir()
    
    def load_documents(self) -> List[Document]:
        """
        Carica tutti i documenti dalla cartella.
        
        Scansiona la cartella (ricorsivamente se configurato) e carica
        tutti i file con estensioni supportate.
        
        Returns:
            Lista di Document caricati
        """
        self.documents = []
        self.pdf_problems = {}
        
        if not self.connect():
            return self.documents
        
        for file_path in self.list_paths():
            doc = self.load_file(file_path)
            if doc:
                self.documents.append(doc)

        return self.documents

    # ------------------------------------------------------------------
    # v1.18.0 — per «Aggiorna»: l'elenco dei file senza leggerli, e un file
    # alla volta
    # ------------------------------------------------------------------

    def list_paths(self) -> List[Path]:
        """I file da indicizzare (estensioni giuste, tolti i nascosti e le cartelle escluse), in ordine."""
        from rag.vault import exclusion_patterns, list_files

        return list_files(
            self.folder_path,
            self.extensions,
            recursive=self.recursive,
            patterns=exclusion_patterns(self.folder_path, self.exclude_patterns),
        )

    def rel_path_of(self, file_path: Path) -> str:
        """Il percorso relativo alla sorgente: spostando la cartella non cambia."""
        try:
            root = Path(self.folder_path).expanduser().resolve()
            return file_path.resolve().relative_to(root).as_posix()
        except (OSError, ValueError):
            try:
                return file_path.relative_to(self.folder_path).as_posix()
            except ValueError:
                return file_path.name

    def file_stats(self) -> Dict[str, Any]:
        """
        {percorso relativo: (file, dimensione, data di modifica in nanosecondi)}
        per tutti i file da indicizzare, senza aprirli: basta per capire quali
        sono rimasti uguali.
        """
        stats = {}
        for file_path in self.list_paths():
            try:
                stat = file_path.stat()
            except OSError:
                continue
            stats[self.rel_path_of(file_path)] = (file_path, stat.st_size, stat.st_mtime_ns)
        return stats

    def load_file(self, file_path: Path) -> Optional[Document]:
        """Un file solo: il Document, o None se è vuoto o non si legge."""
        try:
            return self._load_single_file(file_path)
        except Exception as e:
            print(f"⚠️ Errore caricamento {file_path.name}: {e}")
            return None

    def _load_single_file(self, file_path: Path) -> Optional[Document]:
        """
        Carica un singolo file.
        
        Args:
            file_path: Path del file da caricare
            
        Returns:
            Document se caricato con successo, None altrimenti
        """
        ext = file_path.suffix.lower()

        try:
            # F3 Vault Support: file .canvas Obsidian
            if ext == '.canvas':
                from rag.vault import parse_canvas_file
                content = parse_canvas_file(file_path)
                if content:
                    return Document(str(file_path), content, self._file_metadata(file_path))
                return None

            if ext in [".md", ".txt"]:
                content = self._load_text_file(file_path)
            elif ext in [".html", ".htm"]:
                content = self._load_html_file(file_path)
            elif ext == ".pdf":
                content, problem = self._read_pdf(file_path)
                rel_path = self.rel_path_of(file_path)
                if problem:
                    self.pdf_problems[rel_path] = problem
                    return None
                self.pdf_problems.pop(rel_path, None)
            else:
                return None
            
            if content:
                return Document(str(file_path), content, self._file_metadata(file_path))
        except Exception as e:
            print(f"⚠️ Errore lettura {file_path}: {e}")
        
        return None

    def _file_metadata(self, file_path: Path) -> Dict[str, Any]:
        """
        I dati del file. v1.17.0 — oltre a dimensione e data: il percorso
        relativo alla sorgente (spostando la cartella non cambia), la data di
        modifica in nanosecondi (per confrontarla senza arrotondamenti) e
        l'impronta del contenuto. Finiscono in ogni chunk del file.
        """
        stat = file_path.stat()
        metadata = {
            "file_size": stat.st_size,
            "modified_at": datetime.fromtimestamp(stat.st_mtime).isoformat(),
            # in nanosecondi interi: un numero con la virgola non torna
            # identico da ChromaDB (provato: 1796577182.6315541 → …631554)
            "file_mtime_ns": stat.st_mtime_ns,
            "file_hash": file_fingerprint(file_path),
        }
        metadata["rel_path"] = self.rel_path_of(file_path)
        return metadata
    
    def _load_text_file(self, file_path: Path) -> str:
        """
        Carica file di testo provando diversi encoding.
        
        Args:
            file_path: Path del file
            
        Returns:
            Contenuto del file come stringa
        """
        encodings = ["utf-8", "latin-1", "cp1252"]
        for encoding in encodings:
            try:
                with open(file_path, "r", encoding=encoding) as f:
                    return f.read()
            except UnicodeDecodeError:
                continue
        return ""
    
    def _load_html_file(self, file_path: Path) -> str:
        """
        Carica e pulisce file HTML.
        
        Rimuove tag script, style, nav, footer, header.
        Richiede beautifulsoup4.
        
        Args:
            file_path: Path del file HTML
            
        Returns:
            Testo estratto dall'HTML
        """
        try:
            from bs4 import BeautifulSoup
            html_content = self._load_text_file(file_path)
            if html_content:
                soup = BeautifulSoup(html_content, "html.parser")
                # Rimuovi elementi non testuali
                for tag in soup(["script", "style", "nav", "footer", "header"]):
                    tag.decompose()
                return soup.get_text(separator="\n", strip=True)
        except ImportError:
            print("⚠️ beautifulsoup4 non installato. Installa con: pip install beautifulsoup4")
            return self._load_text_file(file_path)  # Fallback a testo grezzo
        except Exception as e:
            print(f"⚠️ Errore parsing HTML {file_path}: {e}")
        return ""
    
    def _read_pdf(self, file_path: Path):
        """
        v1.19.1 — (testo, problema) di un PDF. Il problema è None se il testo
        c'è; PDF_NO_TEXT se il PDF si apre e ha pagine ma il testo estratto è
        vuoto o di soli spazi (una scansione: solo immagini); PDF_UNREADABLE
        se pypdf non riesce a leggerlo (rovinato, protetto) o non ha pagine.
        Richiede pypdf.
        """
        try:
            from pypdf import PdfReader
        except ImportError:
            print("⚠️ pypdf non installato. Installa con: pip install pypdf")
            return "", PDF_UNREADABLE
        try:
            reader = PdfReader(str(file_path))
            pages = 0
            text_parts = []
            for page in reader.pages:
                pages += 1
                text = page.extract_text()
                # come per i PDF allegati a un messaggio (core/file_processors.py):
                # una pagina di soli spazi non è testo
                if text and text.strip():
                    text_parts.append(text)
        except Exception as e:
            print(f"⚠️ Errore lettura PDF {file_path}: {e}")
            return "", PDF_UNREADABLE
        if not pages:
            return "", PDF_UNREADABLE
        if not text_parts:
            return "", PDF_NO_TEXT
        return "\n\n".join(text_parts), None

    def get_stats(self) -> Dict[str, Any]:
        """
        Ritorna statistiche della cartella caricata.
        
        Returns:
            Dizionario con statistiche
        """
        stats = super().get_stats()
        stats["folder_path"] = self.folder_path
        stats["extensions"] = self.extensions
        stats["recursive"] = self.recursive
        stats["exclude_patterns"] = self.exclude_patterns or []
        return stats
