# rag/vector_store.py
# DeepAiUG v1.18.1 - Vector Store per RAG: un indice per sorgente
# ============================================================================

import json
import shutil
import sqlite3
import time
import uuid
from contextlib import contextmanager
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
# v1.17.0 — la raccolta unica di prima: si adotta così com'è (vedi list_indexes)
COLLECTION_NAME = index_info.LEGACY_COLLECTION
# v1.17.0 — l'indice in uso è una preferenza, in un file piccolo accanto a
# vectorstore/: deve restare fra un avvio e l'altro, e non è un dato di un
# indice (metterla nei metadati vorrebbe dire scrivere su più raccolte a ogni
# cambio). Se manca o indica un indice che non c'è più, vale il più recente.
ACTIVE_INDEX_FILE = "active_index.json"
# Le raccolte provvisorie rimaste da un'indicizzazione interrotta si tolgono
# all'avvio: una volta per processo e per cartella, non a ogni scheda del
# browser (una scheda nuova non deve togliere la provvisoria di un'altra che
# sta indicizzando).
_cleaned_paths = set()
# v1.18.0 — le raccolte su cui qualcuno sta scrivendo in questo momento, in
# questo processo: (cartella, nome) → chi (lo store di quella scheda). Le
# schede del browser stanno tutte nello stesso processo: così una scheda non
# propone «Riprendi» né «Butta via» per un'indicizzazione che un'altra scheda
# sta facendo, e non ci scrive sopra. Serve sapere anche CHI: se in una scheda
# si preme un altro pulsante mentre indicizza, Streamlit fa ripartire subito
# la pagina e il lavoro di prima si ferma solo alla fine del blocco in corso;
# per qualche secondo la stessa scheda vede il proprio lavoro «ancora in corso».
_working = {}
# v1.16.3 — per un indice fatto prima della 1.16.3 i documenti si contano una
# volta dai metadati dei chunk, a pagine di questa misura
_LEGACY_SCAN_PAGE = 5000


class SimpleVectorStore:
    """
    Gli indici della Knowledge Base in ChromaDB, con fallback in memoria.

    v1.17.0 — ogni sorgente ha la sua raccolta (rag/index_info.py dà i nomi);
    `collection` è l'indice in uso, quello in cui si cerca. Il registro degli
    indici sono le raccolte stesse con i loro metadati.

    Attributes:
        persist_path: Percorso per persistenza ChromaDB
        use_chromadb: Se True, usa ChromaDB
        collection: La raccolta dell'indice in uso (None se non ce n'è)
        active_name: Il nome della raccolta in uso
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
        self.active_name: Optional[str] = None
        self.active_stale = False
        self.client = None
        # v1.16.1 — il messaggio se il modello degli embedding non si carica:
        # allora la KB non si usa e non si tocca (niente altro embedding)
        self.embedding_error: Optional[str] = None
        # v1.16.3 — i dati dell'indice quando ChromaDB non c'è (store in memoria)
        self._memory_index_info: Dict[str, Any] = {}
        # v1.17.0 — che cosa dire se l'indice in uso è stato rifatto o
        # cancellato da un'altra scheda del browser
        self.index_changed: Optional[str] = None
        self._init_store()

    def _init_store(self):
        """
        Apre ChromaDB se disponibile e sceglie l'indice in uso.

        v1.17.0 — qui non si crea e non si cancella nessuna raccolta. Fino
        alla 1.16.3 una raccolta fatta con un altro modello degli embedding
        veniva azzerata in silenzio: ora resta, e l'indice risulta «da rifare»
        (vedi list_indexes).
        """
        try:
            import chromadb

            # Crea directory se non esiste
            Path(self.persist_path).mkdir(parents=True, exist_ok=True)

            # v1.16.1 — senza il modello configurato non si apre niente: le
            # raccolte sul disco restano come sono
            self.embedding_error = embedding_unavailable()
            if self.embedding_error:
                self.use_chromadb = False
                self.collection = None
                return

            self.client = chromadb.PersistentClient(path=self.persist_path)
            self.use_chromadb = True
            self._cleanup_provisional()
            self._select(self._read_active())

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

    # ------------------------------------------------------------------
    # v1.17.0 — gli indici: l'elenco, quello in uso, rifare, cancellare
    # ------------------------------------------------------------------

    def _base_metadata(self) -> Dict[str, Any]:
        return {
            "description": "Knowledge Base for Wiki RAG",
            "embedding_model": get_active_model_tag(),
        }

    def _active_file(self) -> Path:
        return Path(self.persist_path).parent / ACTIVE_INDEX_FILE

    def _read_active(self) -> Optional[str]:
        try:
            return json.loads(self._active_file().read_text(encoding="utf-8")).get("active")
        except (OSError, ValueError, AttributeError):
            return None

    def _write_active(self, name: Optional[str]):
        try:
            if name:
                self._active_file().write_text(
                    json.dumps({"active": name}, ensure_ascii=False), encoding="utf-8"
                )
            else:
                self._active_file().unlink(missing_ok=True)
        except OSError as e:
            print(f"⚠️ Indice in uso non ricordato: {e}")

    def _names(self) -> List[str]:
        return [c.name for c in self.client.list_collections()]

    def _fresh(self, name: Optional[str]):
        """La raccolta `name` riletta da ChromaDB (senza funzione degli embedding), o None."""
        return next((c for c in self.client.list_collections() if c.name == name), None)

    def _delete_if_exists(self, name: str, keep_folders: bool = False) -> List[str]:
        """
        Toglie la raccolta `name`, se c'è, e la cartella del suo indice.
        Con keep_folders la cartella resta e tornano i suoi nomi: la toglie
        dopo chi chiama, con _remove_folders (in «Rifai», solo quando
        l'indice nuovo è al suo posto).
        """
        if name not in self._names():
            return []
        folders = self._segment_ids(name)
        self.client.delete_collection(name)
        if keep_folders:
            return folders
        self._remove_folders(folders)
        return []

    # ------------------------------------------------------------------
    # v1.18.1 — le cartelle degli indici tolti
    #
    # ChromaDB 1.4.1 tiene l'indice di ogni raccolta in una cartella dentro
    # quella del vectorstore, con il nome (un UUID) del suo segmento
    # «vector» (tabella segments di chroma.sqlite3). Quando una raccolta
    # viene tolta la cancella dal database ma lascia la cartella sul disco.
    # Qui si cancella solo una cartella che: sta direttamente dentro la
    # cartella del vectorstore, ha un nome a UUID, non è un collegamento, e
    # non è il segmento di nessuna raccolta che c'è nel database. Se il
    # database non si legge non si cancella niente.
    # ------------------------------------------------------------------

    def _db_query(self, sql: str, args=()) -> Optional[List[tuple]]:
        """Una lettura (sola lettura) da chroma.sqlite3; None se non si riesce."""
        db = Path(self.persist_path) / "chroma.sqlite3"
        if not db.is_file():
            return None
        try:
            con = sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro", uri=True, timeout=5)
            try:
                return con.execute(sql, args).fetchall()
            finally:
                con.close()
        except (sqlite3.Error, OSError, ValueError) as e:
            print(f"⚠️ Database degli indici non leggibile: {e}")
            return None

    def _segment_ids(self, name: str) -> List[str]:
        """I segmenti della raccolta `name`: fra questi c'è il nome della cartella del suo indice."""
        rows = self._db_query(
            "SELECT s.id FROM segments s JOIN collections c ON s.collection = c.id WHERE c.name = ?",
            (name,),
        )
        return [str(r[0]) for r in rows or []]

    def _live_segment_ids(self) -> Optional[set]:
        """I segmenti di tutte le raccolte che ci sono (anche le provvisorie); None se non si sa."""
        rows = self._db_query("SELECT id FROM segments")
        return None if rows is None else {str(r[0]).lower() for r in rows}

    def _is_removable(self, folder: Path, live: Optional[set]) -> bool:
        """La regola: solo una cartella a UUID, figlia diretta, che nessuna raccolta usa."""
        if live is None:
            return False
        try:
            # il nome esatto che scrive ChromaDB: minuscolo, con i trattini
            if str(uuid.UUID(folder.name)) != folder.name:
                return False
        except ValueError:
            return False
        try:
            if folder.is_symlink() or not folder.is_dir():
                return False
            if folder.parent.resolve() != Path(self.persist_path).resolve():
                return False
        except OSError:
            return False
        return folder.name not in live

    def _remove_folders(self, names) -> List[str]:
        """
        Cancella le cartelle `names` (nomi di segmenti di una raccolta appena
        tolta) che la regola permette. Se una non si cancella (su Windows un
        file ancora aperto non si cancella) l'app va avanti: lo scrive, e la
        cartella resta per «Libera spazio». Torna i nomi di quelle tolte.
        """
        removed = []
        if not names:
            return removed
        live = self._live_segment_ids()
        for name in names:
            folder = Path(self.persist_path) / str(name)
            if not self._is_removable(folder, live):
                continue
            try:
                shutil.rmtree(folder)
                removed.append(folder.name)
            except OSError as e:
                print(f"⚠️ Cartella dell'indice tolto non cancellata (resta per «Libera spazio»): "
                      f"{folder.name}: {e}")
        return removed

    @staticmethod
    def _folder_bytes(folder: Path) -> int:
        total = 0
        try:
            for item in folder.rglob("*"):
                try:
                    if item.is_file() and not item.is_symlink():
                        total += item.stat().st_size
                except OSError:
                    pass
        except OSError:
            pass
        return total

    def orphan_folders(self) -> Dict[str, Any]:
        """
        Le cartelle di indici vecchi che nessuna raccolta usa più (lasciate
        dalle versioni di prima, o da una cancellazione non riuscita):
        {"count", "bytes", "names"}. Solo lettura.
        """
        empty = {"count": 0, "bytes": 0, "names": []}
        if self.embedding_error or not (self.use_chromadb and self.client):
            return empty
        live = self._live_segment_ids()
        if live is None:
            return empty
        try:
            folders = sorted(Path(self.persist_path).iterdir())
        except OSError:
            return empty
        found = [f for f in folders if self._is_removable(f, live)]
        return {
            "count": len(found),
            "bytes": sum(self._folder_bytes(f) for f in found),
            "names": [f.name for f in found],
        }

    def cleanup_blocked(self) -> Optional[str]:
        """
        Perché adesso «Libera spazio» non si può fare, o None. Non si pulisce
        mentre in una scheda qualunque c'è un'indicizzazione in corso, né
        finché c'è un'indicizzazione a metà da riprendere o buttare via.
        """
        if any(path == self.persist_path for path, _ in _working):
            return "c'è un'indicizzazione in corso"
        if self.list_interrupted():
            return "c'è un'indicizzazione a metà: prima «Riprendi» o «Butta via»"
        return None

    def remove_orphan_folders(self) -> Dict[str, Any]:
        """
        «Libera spazio»: cancella le cartelle di orphan_folders(). Mai da
        sola: la chiama solo il pulsante, dopo la conferma. Torna
        {"count", "bytes", "failed", "blocked"}.
        """
        result = {"count": 0, "bytes": 0, "failed": 0, "blocked": self.cleanup_blocked()}
        if result["blocked"]:
            return result
        for name in self.orphan_folders()["names"]:
            folder = Path(self.persist_path) / name
            # si riguarda il database a ogni cartella: una raccolta può nascere intanto
            if not self._is_removable(folder, self._live_segment_ids()):
                continue
            size = self._folder_bytes(folder)
            try:
                shutil.rmtree(folder)
                result["count"] += 1
                result["bytes"] += size
            except OSError as e:
                result["failed"] += 1
                print(f"⚠️ Cartella di un indice vecchio non cancellata: {name}: {e}")
        return result

    def _cleanup_provisional(self):
        """
        All'avvio: le raccolte provvisorie rimaste si tolgono, tranne due
        casi. Una provvisoria completa (i dati dell'indice già scritti: l'app
        si è fermata proprio durante lo scambio) prende il posto che le
        spettava. E, dalla 1.18.0, una provvisoria di un'indicizzazione a
        gruppi rimasta a metà resta: si può riprendere (list_interrupted).
        """
        if self.persist_path in _cleaned_paths:
            return
        _cleaned_paths.add(self.persist_path)
        try:
            collections = self.client.list_collections()
            names = {c.name for c in collections}
            for col in collections:
                if not col.name.endswith(index_info.TMP_SUFFIX):
                    continue
                final = col.name[: -len(index_info.TMP_SUFFIX)]
                complete = (col.metadata or {}).get(index_info.META_PREFIX + "at")
                if complete and final not in names:
                    col.modify(name=final)
                    print(f"ℹ️ Indice «{final}» completato dopo un'interruzione.")
                elif not complete and (col.metadata or {}).get(index_info.META_PREFIX + "building"):
                    # v1.18.0 — un'indicizzazione a gruppi rimasta a metà: non
                    # si butta, il pannello propone «Riprendi» e «Butta via»
                    print(f"ℹ️ Indicizzazione interrotta, si può riprendere: {col.name}")
                else:
                    self._delete_if_exists(col.name)
                    print(f"ℹ️ Tolta una raccolta provvisoria rimasta: {col.name}")
        except Exception as e:
            print(f"⚠️ Raccolte provvisorie non controllate: {e}")

    def list_indexes(self) -> List[Dict[str, Any]]:
        """
        Gli indici che ci sono, dal più recente. Si ricava da ChromaDB, così
        non può restare vecchio; costa poco: i metadati e il numero dei chunk
        di ogni raccolta, mai i chunk.

        Ogni voce: name (la raccolta), info (i dati dell'indice), chunk_count,
        document_count, embedding_model, stale (fatto con un altro modello
        degli embedding: «da rifare»), legacy (la raccolta di prima della
        1.17.0, adottata con il suo nome).

        La raccolta di prima (wiki_knowledge_base) si adotta lasciandole il
        nome: se ha la sorgente registrata è l'indice di quella sorgente,
        altrimenti resta come «indice precedente (sorgente non registrata)».
        Per un indice senza il numero dei documenti (fatto prima della 1.16.3)
        lo si conta UNA volta dai «source» dei chunk e lo si registra.
        """
        if not self.ready():
            return []
        if not (self.use_chromadb and self.client):
            if not self.chunks:
                return []
            info = dict(self._memory_index_info)
            return [{
                "name": "memoria", "info": info, "chunk_count": len(self.chunks),
                "document_count": int(info.get("documents", 0) or 0),
                "embedding_model": None, "stale": False, "legacy": False,
            }]
        entries = []
        active_tag = get_active_model_tag()
        try:
            collections = self.client.list_collections()
        except Exception as e:
            print(f"⚠️ Elenco degli indici non leggibile: {e}")
            return []
        for col in collections:
            if not index_info.is_index_collection(col.name):
                continue
            try:
                metadata = col.metadata or {}
                count = col.count()
                info = index_info.from_metadata(metadata)
                if count == 0 and not index_info.is_recorded(info):
                    continue  # una raccolta vuota lasciata da una versione di prima
                adopted = {}
                if "documents" not in info and count > 0:
                    adopted["documents"] = self._count_legacy_documents(col)
                if index_info.is_recorded(info) and "key" not in info:
                    # un indice fatto con la 1.16.3: gli si aggiungono, una
                    # volta, la chiave e il tipo di vault (per l'icona)
                    adopted.update(index_info.adoption_fields(info))
                if adopted:
                    info.update(adopted)
                    col.modify(metadata={**metadata, **index_info.to_metadata(info)})
                entries.append({
                    "name": col.name,
                    "info": info,
                    "chunk_count": count,
                    "document_count": int(info.get("documents", 0) or 0),
                    "embedding_model": metadata.get("embedding_model"),
                    "stale": metadata.get("embedding_model") != active_tag,
                    "legacy": col.name == index_info.LEGACY_COLLECTION,
                })
            except Exception as e:
                print(f"⚠️ Indice «{col.name}» non leggibile: {e}")
        # dal più recente; quelli senza data in fondo
        entries.sort(key=lambda e: str(e["info"].get("at") or ""), reverse=True)
        return entries

    def _select(self, name: Optional[str], entries: Optional[List[Dict[str, Any]]] = None) -> bool:
        """Mette in uso l'indice `name`; se non c'è, il più recente; se non ce ne sono, nessuno."""
        if not (self.use_chromadb and self.client):
            return False
        entries = self.list_indexes() if entries is None else entries
        entry = next((e for e in entries if e["name"] == name), None) or (entries[0] if entries else None)
        if entry is None:
            self.collection, self.active_name, self.active_stale = None, None, False
            return False
        try:
            if entry["stale"]:
                # fatto con un altro modello: si apre senza la funzione degli
                # embedding di adesso, solo per contarlo e poterlo cancellare
                collection = self._fresh(entry["name"])
                if collection is None:
                    raise LookupError(entry["name"])
            else:
                kwargs = {"name": entry["name"]}
                embedding_fn = get_embedding_function()
                if embedding_fn is not None:
                    kwargs["embedding_function"] = embedding_fn
                collection = self.client.get_collection(**kwargs)
        except Exception as e:
            print(f"⚠️ Indice «{entry['name']}» non apribile: {e}")
            self.collection, self.active_name, self.active_stale = None, None, False
            return False
        self.collection = collection
        self.active_name = entry["name"]
        self.active_stale = bool(entry["stale"])
        return entry["name"] == name

    def use_index(self, name: str) -> bool:
        """Mette in uso un indice e se lo ricorda per il prossimo avvio."""
        if not self.ready() or not (self.use_chromadb and self.client):
            return False
        found = self._select(name)
        if found:
            self._write_active(name)
        return found

    def active_entry(self) -> Optional[Dict[str, Any]]:
        """La voce dell'indice in uso (None se non ce n'è)."""
        entries = self.list_indexes()
        if not (self.use_chromadb and self.client):
            return entries[0] if entries else None
        return next((e for e in entries if e["name"] == self.active_name), None)

    def check_active(self):
        """
        v1.17.0 — Due schede del browser hanno ciascuna la sua raccolta in
        mano. Se un'altra scheda ha rifatto o cancellato l'indice in uso, la
        raccolta in mano non esiste più: si rilegge l'elenco e si lascia un
        messaggio chiaro (index_changed) invece di un errore di ChromaDB.
        """
        if not (self.use_chromadb and self.client) or self.embedding_error:
            return
        if self.collection is None:
            # un indice può essere nato in un'altra scheda
            self._select(self._read_active())
            return
        try:
            self.collection.count()
            return
        except Exception:
            pass
        lost = self.active_name
        entries = self.list_indexes()
        if any(e["name"] == lost for e in entries):
            self._select(lost, entries)
            self.index_changed = (
                "ℹ️ L'indice in uso è stato rifatto da un'altra scheda: ora uso quello nuovo."
            )
        else:
            self._select(self._read_active(), entries)
            now = self.active_entry()
            self.index_changed = (
                "ℹ️ L'indice che era in uso non c'è più (cancellato o rifatto da un'altra scheda). "
                + (f"Ora è in uso «{index_info.entry_name(now)}»." if now else "Non c'è nessun indice.")
            )

    def _default_collection(self):
        """
        Chi usa lo store da solo, senza KnowledgeBaseManager e senza un indice
        in uso (i test, uno script), scrive come prima della 1.17.0 nella
        raccolta wiki_knowledge_base, che poi è un indice come gli altri.
        """
        try:
            kwargs = {"name": COLLECTION_NAME, "metadata": self._base_metadata()}
            embedding_fn = get_embedding_function()
            if embedding_fn is not None:
                kwargs["embedding_function"] = embedding_fn
            self.collection = self.client.get_or_create_collection(**kwargs)
            self.active_name, self.active_stale = COLLECTION_NAME, False
            return self.collection
        except Exception as e:
            print(f"❌ Raccolta non creata: {e}")
            return None

    def begin_index(self, name: str):
        """
        Apre la raccolta provvisoria in cui si costruisce (o si rifà) l'indice
        `name`. L'indice che c'è già non viene toccato finché commit_index non
        mette la provvisoria al suo posto.

        v1.18.0 — se un'altra scheda ci sta già scrivendo, non si apre (None).
        Per cartelle e vault chi chiama ci scrive subito i dati della sorgente
        con «building»: così, se resta a metà, non si butta all'avvio e si
        può riprendere (list_interrupted).
        """
        if not self.ready() or not (self.use_chromadb and self.client):
            return None
        tmp_name = name + index_info.TMP_SUFFIX
        if self.is_working(tmp_name):
            print(f"⚠️ «{name}» è già in corso di indicizzazione in un'altra scheda")
            return None
        try:
            self._delete_if_exists(tmp_name)  # rimasta da un tentativo di prima
            kwargs = {"name": tmp_name, "metadata": self._base_metadata()}
            embedding_fn = get_embedding_function()
            if embedding_fn is not None:
                kwargs["embedding_function"] = embedding_fn
            return self.client.create_collection(**kwargs)
        except Exception as e:
            print(f"❌ Raccolta provvisoria non creata: {e}")
            return None

    # ------------------------------------------------------------------
    # v1.18.0 — «Aggiorna» e la ripresa (il lavoro per file è in rag/incremental.py)
    # ------------------------------------------------------------------

    def is_working(self, name: str) -> bool:
        """True se in questo processo qualcuno sta scrivendo nella raccolta `name`."""
        return (self.persist_path, name) in _working

    def is_mine(self, name: str) -> bool:
        """True se a scrivere nella raccolta `name` è questo stesso store (questa scheda)."""
        return _working.get((self.persist_path, name)) == id(self)

    def wait_until_idle(self, name: str, timeout: float = 20.0) -> bool:
        """
        Aspetta che nessuno scriva più nella raccolta `name` (al massimo
        `timeout` secondi). Serve quando è il lavoro di prima di questa stessa
        scheda che si sta fermando: finisce il blocco in corso e smette.
        """
        deadline = time.monotonic() + timeout
        while self.is_working(name):
            if time.monotonic() >= deadline:
                return False
            time.sleep(0.2)
        return True

    @contextmanager
    def working(self, name: str):
        """Segna la raccolta `name` come «ci sto scrivendo», finché dura il blocco."""
        key = (self.persist_path, name)
        _working[key] = id(self)
        try:
            yield
        finally:
            _working.pop(key, None)

    def open_index(self, name: str):
        """La raccolta `name` aperta per scriverci (con la funzione degli embedding), o None."""
        if not self.ready() or not (self.use_chromadb and self.client):
            return None
        try:
            kwargs = {"name": name}
            embedding_fn = get_embedding_function()
            if embedding_fn is not None:
                kwargs["embedding_function"] = embedding_fn
            return self.client.get_collection(**kwargs)
        except Exception as e:
            print(f"⚠️ Indice «{name}» non apribile: {e}")
            return None

    def write_info(self, collection, info: Dict[str, Any]) -> bool:
        """Scrive i dati dell'indice (tutti: quelli che mancano in `info` spariscono)."""
        try:
            collection.modify(metadata={**self._base_metadata(), **index_info.to_metadata(info)})
            return True
        except Exception as e:
            print(f"⚠️ Dati dell'indice non registrati: {e}")
            return False

    def set_info_fields(self, name: str, fields: Dict[str, Any]) -> bool:
        """
        v1.19.0 — Cambia solo alcuni dati registrati con la raccolta `name`
        (per esempio le cartelle escluse) e lascia tutto il resto com'è,
        compreso il modello degli embedding con cui è stata fatta: un indice
        «da rifare» resta «da rifare». Non tocca i chunk.
        """
        if not (self.use_chromadb and self.client):
            return False
        try:
            fresh = self._fresh(name)
            if fresh is None:
                return False
            metadata = {k: v for k, v in (fresh.metadata or {}).items() if v is not None}
            metadata.update(index_info.to_metadata(fields))
            fresh.modify(metadata=metadata)
            return True
        except Exception as e:
            print(f"⚠️ Dati dell'indice non registrati: {e}")
            return False

    def read_info(self, name: str) -> Dict[str, Any]:
        """I dati registrati con la raccolta `name`, riletti da ChromaDB."""
        fresh = self._fresh(name) if (self.use_chromadb and self.client) else None
        return index_info.from_metadata(fresh.metadata) if fresh is not None else {}

    def list_interrupted(self) -> List[Dict[str, Any]]:
        """
        Le indicizzazioni rimaste a metà che si possono riprendere: le
        raccolte provvisorie di un'indicizzazione a gruppi. Ogni voce: name
        (la provvisoria), final (il nome che avrà l'indice), info (sorgente,
        parametri, file fatti e file in tutto), chunk_count, working (un'altra
        scheda ci sta lavorando adesso; mine: è questa stessa scheda, il cui
        lavoro di prima si sta fermando), stale (fatta con un altro modello
        degli embedding: non si riprende). Solo metadati, mai i chunk.
        """
        if not self.ready() or not (self.use_chromadb and self.client):
            return []
        found = []
        active_tag = get_active_model_tag()
        try:
            collections = self.client.list_collections()
        except Exception as e:
            print(f"⚠️ Raccolte provvisorie non leggibili: {e}")
            return []
        for col in collections:
            metadata = col.metadata or {}
            if not col.name.endswith(index_info.TMP_SUFFIX):
                continue
            if not metadata.get(index_info.META_PREFIX + "building"):
                continue
            if metadata.get(index_info.META_PREFIX + "at"):
                continue  # completa: aspetta solo lo scambio
            try:
                found.append({
                    "name": col.name,
                    "final": col.name[: -len(index_info.TMP_SUFFIX)],
                    "info": index_info.from_metadata(metadata),
                    "chunk_count": col.count(),
                    "working": self.is_working(col.name),
                    "mine": self.is_mine(col.name),
                    "embedding_model": metadata.get("embedding_model"),
                    "stale": metadata.get("embedding_model") != active_tag,
                })
            except Exception as e:
                print(f"⚠️ Raccolta provvisoria «{col.name}» non leggibile: {e}")
        return found

    def discard_interrupted(self, tmp_name: str) -> bool:
        """«Butta via»: toglie una raccolta provvisoria rimasta a metà, e solo quella."""
        if not tmp_name.endswith(index_info.TMP_SUFFIX) or self.is_working(tmp_name):
            return False
        try:
            self._delete_if_exists(tmp_name)
            return True
        except Exception as e:
            print(f"❌ Raccolta provvisoria non tolta: {e}")
            return False

    def abort_index(self, provisional):
        """Butta la raccolta provvisoria: l'indice di prima resta com'era."""
        try:
            self._delete_if_exists(provisional.name)
        except Exception as e:
            print(f"⚠️ Raccolta provvisoria non tolta (lo sarà al prossimo avvio): {e}")

    def commit_index(self, provisional, name: str, info: Dict[str, Any], replaces=()) -> bool:
        """
        La provvisoria è completa: riceve i dati dell'indice, poi prende il
        posto della raccolta vecchia (e di `replaces`: la raccolta di prima
        della 1.17.0, se era l'indice di questa sorgente) e diventa l'indice
        in uso.
        """
        try:
            provisional.modify(
                metadata={**self._base_metadata(), **index_info.to_metadata(info)}
            )
            old_folders = []
            for old in {name, *replaces}:
                old_folders += self._delete_if_exists(old, keep_folders=True)
            provisional.modify(name=name)
        except Exception as e:
            print(f"❌ Indice non messo al suo posto: {e}")
            return False
        # v1.18.1 — la cartella dell'indice vecchio si toglie solo adesso che
        # quello nuovo è al suo posto
        self._remove_folders(old_folders)
        return self.use_index(name)

    def delete_index(self, name: str) -> bool:
        """Cancella un indice, e solo quello. Se era in uso, passa al più recente."""
        if not self.ready():
            return False
        if not (self.use_chromadb and self.client):
            self.chunks, self.embeddings, self._memory_index_info = [], [], {}
            return True
        try:
            self._delete_if_exists(name)
        except Exception as e:
            print(f"❌ Indice non cancellato: {e}")
            return False
        if name == self.active_name or self.collection is None:
            self._select(None)
            self._write_active(self.active_name)
        return True

    def add_chunks(
        self,
        chunks: List[Chunk],
        embeddings: List[List[float]] = None,
        progress_callback: Callable = None,
        collection=None,
    ) -> int:
        """
        Aggiunge chunks al vector store a blocchi piccoli, con la barra che
        avanza a ogni blocco.

        Args:
            chunks: Lista di Chunk da aggiungere
            embeddings: Embeddings pre-calcolati (opzionale)
            progress_callback: Callback(status: str, progress: float) per aggiornamenti
            collection: La raccolta in cui scrivere (v1.17.0: la provvisoria
                di begin_index); senza, l'indice in uso

        Returns:
            Il numero dei chunk aggiunti (v1.16.3): se è meno di len(chunks)
            qualcosa è andato storto e l'indice è incompleto.
        """
        if not chunks:
            return 0
        if not self.ready():
            print(f"⚠️ Indicizzazione non fatta: {self.embedding_error}")
            return 0

        target = collection if collection is not None else self.collection
        if target is None and self.use_chromadb:
            target = self._default_collection()
        if self.use_chromadb and target is not None:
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

                    target.add(**add_kwargs)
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
        elif self.use_chromadb:
            print("❌ Nessun indice in cui scrivere")
            return 0
        else:
            # Fallback: store in memoria
            self.chunks.extend(chunks)
            return len(chunks)

    # ------------------------------------------------------------------
    # v1.16.3 — che cosa c'è nell'indice (vedi rag/index_info.py)
    # ------------------------------------------------------------------

    def set_index_info(self, info: Dict[str, Any]) -> bool:
        """
        Registra i dati dell'indice nei metadati della raccolta. Stanno con la
        raccolta: quando si svuota o si ricrea, spariscono con lei.
        """
        if not self.ready():
            return False
        if self.use_chromadb:
            if self.collection is None:
                return False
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
        I dati dell'indice in uso. Non legge i chunk: solo i metadati della
        raccolta. (Il numero dei documenti di un indice fatto prima della
        1.16.3 lo conta e lo registra list_indexes, una volta.)
        """
        if not self.ready():
            return {}
        if not self.use_chromadb:
            return dict(self._memory_index_info)
        if self.collection is None:
            return {}
        try:
            # la raccolta in mano tiene i metadati di quando è stata aperta:
            # si rileggono dall'elenco
            fresh = self._fresh(self.active_name) or self.collection
            info = index_info.from_metadata(fresh.metadata)
            if "documents" not in info and fresh.count() > 0:
                info["documents"] = self._count_legacy_documents(fresh)
                fresh.modify(metadata={**(fresh.metadata or {}), **index_info.to_metadata(info)})
            return info
        except Exception as e:
            print(f"⚠️ Dati dell'indice non leggibili: {e}")
            return {}

    def _count_legacy_documents(self, collection) -> int:
        """I «source» distinti nei metadati dei chunk, letti a pagine."""
        sources = set()
        offset = 0
        while True:
            page = collection.get(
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
        if self.use_chromadb:
            # v1.17.0 — si cerca nell'indice in uso, e solo in quello
            self.check_active()
            if self.collection is None or self.active_stale:
                return []  # nessun indice, o un indice «da rifare»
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
        if self.use_chromadb:
            self.check_active()
            if self.collection is None:
                return {
                    "chunk_count": 0,
                    "using_chromadb": True,
                    "persist_path": self.persist_path,
                    "embedding_model": None,
                    "index_name": None,
                    "stale": False,
                }
            try:
                count = self.collection.count()
                stored_meta = self.collection.metadata or {}
                return {
                    "chunk_count": count,
                    "using_chromadb": True,
                    "persist_path": self.persist_path,
                    "embedding_model": stored_meta.get("embedding_model"),
                    "index_name": self.active_name,   # v1.17.0
                    "stale": self.active_stale,       # v1.17.0 — «da rifare»
                }
            except Exception:
                pass

        return {
            "chunk_count": len(self.chunks),
            "using_chromadb": False,
            "persist_path": None,
            "embedding_model": None,
        }

    def clear(self):
        """Cancella l'indice in uso (v1.17.0: solo quello; gli altri restano)."""
        if not self.ready():
            return  # v1.16.1 — senza il modello non si tocca niente
        if self.use_chromadb and self.active_name:
            self.delete_index(self.active_name)

        self.chunks = []
        self.embeddings = []
        self._memory_index_info = {}

    def is_empty(self) -> bool:
        """Verifica se il vector store è vuoto."""
        stats = self.get_stats()
        return stats.get("chunk_count", 0) == 0
