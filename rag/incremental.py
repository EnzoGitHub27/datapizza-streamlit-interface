# rag/incremental.py
# DeepAiUG v1.18.0 - Solo i file cambiati, e la ripresa
# ============================================================================
# Fino alla 1.17.0 un indice si poteva solo rifare per intero. Qui c'è il
# lavoro per file, usato in tre casi che sono lo stesso mestiere:
#   - «Aggiorna»: si confronta la cartella con l'indice e si scrive solo
#     quello che serve, nell'indice vivo;
#   - la prima indicizzazione e «Rifai»: lo stesso confronto con una raccolta
#     provvisoria vuota, dove tutti i file risultano nuovi;
#   - «Riprendi»: lo stesso confronto con una provvisoria rimasta a metà.
#
# Come si riconosce un file (i dati stanno in ogni suo chunk, dalla 1.17.0):
#   - uguale: stessa dimensione e stessa data di modifica (in nanosecondi);
#   - toccato: data o dimensione diverse ma stessa impronta del contenuto: si
#     aggiorna il dato, nessun embedding;
#   - cambiato: impronta diversa: si tolgono tutti i suoi chunk, per rel_path
#     e non per ID, e si rimettono;
#   - a metà: nell'indice ha meno chunk di quelli dichiarati (file_chunks), o
#     chunk con impronte diverse: una scrittura interrotta. Se il file nel
#     frattempo non è cambiato si scrivono solo i chunk che mancano, altrimenti
#     si rifà: non resta mai con metà dei chunk.
#
# Si scrive a gruppi di file (GROUP_CHUNKS chunk circa), con i chunk ordinati
# per lunghezza dentro il gruppo: ogni gruppo scritto è lavoro salvato.
#
# Qui non c'è Streamlit; ChromaDB arriva come raccolta già aperta.
# ============================================================================

import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from .models import Chunk, Document, FILE_CHUNKS_FIELD
from .embeddings import format_remaining

# Un gruppo di file: dieci blocchi da 32. Abbastanza grande perché ordinare i
# chunk per lunghezza renda (vedi EMBED_BATCH_SIZE in rag/vector_store.py),
# abbastanza piccolo perché un'interruzione costi meno di un minuto di lavoro.
GROUP_CHUNKS = 320
# I metadati dei chunk si leggono a pagine di questa misura. Misurato su un
# indice finto da 50.000 chunk di 2.929 file: 3,3 s per averli tutti (06/12/2026,
# portatile i7), per questo non si tiene un elenco dei file a parte.
SCAN_PAGE = 5000
# I chunk di più file si tolgono insieme, a fette di questa misura
DELETE_SLICE = 50


class IndexedFile:
    """Che cosa c'è nell'indice di un file: ricavato dai metadati dei suoi chunk."""

    __slots__ = ("count", "expected", "stats", "hashes", "indexes")

    def __init__(self):
        self.count = 0
        self.indexes = set()    # i numeri dei chunk che ci sono
        self.expected = set()   # i valori di file_chunks visti (vuoto negli indici della 1.17.0)
        self.stats = set()      # (dimensione, data in nanosecondi)
        self.hashes = set()

    @property
    def half(self) -> bool:
        """True se la scrittura di questo file è rimasta a metà."""
        if len(self.hashes) != 1 or len(self.expected) > 1:
            return True
        return bool(self.expected) and self.count != next(iter(self.expected))

    @property
    def file_hash(self) -> Optional[str]:
        return next(iter(self.hashes)) if len(self.hashes) == 1 else None


def scan_index(collection, progress: Callable[[int, int], None] = None):
    """
    Quali file ci sono nell'indice: {rel_path: IndexedFile}, più il numero dei
    chunk senza i dati del file (un indice fatto prima della 1.17.0) e il
    totale dei chunk. Legge solo i metadati, a pagine.
    """
    files: Dict[str, IndexedFile] = {}
    without_data = 0
    total = collection.count()
    offset = 0
    while offset < total:
        page = collection.get(include=["metadatas"], limit=SCAN_PAGE, offset=offset)
        metadatas = page.get("metadatas") or []
        if not metadatas:
            break
        for meta in metadatas:
            meta = meta or {}
            rel_path, file_hash = meta.get("rel_path"), meta.get("file_hash")
            if not rel_path or not file_hash:
                without_data += 1
                continue
            item = files.get(rel_path)
            if item is None:
                item = files[rel_path] = IndexedFile()
            item.count += 1
            item.indexes.add(meta.get("chunk_index"))
            item.hashes.add(file_hash)
            item.stats.add((meta.get("file_size"), meta.get("file_mtime_ns")))
            if meta.get(FILE_CHUNKS_FIELD) is not None:
                item.expected.add(int(meta[FILE_CHUNKS_FIELD]))
        offset += len(metadatas)
        if progress:
            progress(min(offset, total), total)
    return files, without_data, total


def has_file_data(collection) -> bool:
    """False per un indice senza i dati per file (basta guardare un chunk)."""
    page = collection.get(include=["metadatas"], limit=1)
    metadatas = page.get("metadatas") or []
    if not metadatas:
        return True  # vuoto: non c'è niente che manchi
    meta = metadatas[0] or {}
    return bool(meta.get("rel_path") and meta.get("file_hash"))


class Plan:
    """Che cosa c'è da fare per portare l'indice a come è la cartella adesso."""

    def __init__(self):
        self.new: List[Document] = []
        self.changed: List[Document] = []
        self.half: List[Document] = []
        self.touched: List[Document] = []
        self.removed: List[str] = []       # rel_path che nell'indice ci sono e nella cartella no
        self.excluded = 0                  # di questi, quelli che sul disco ci sono ancora: ora esclusi o nascosti
        self.unchanged = 0
        self.empty_docs = 0                # documenti letti che non danno chunk
        # v1.19.1 — i PDF che non entrano: non sono mai nell'indice, quindi
        # ogni confronto li riapre e l'elenco è sempre quello di adesso
        self.pdf_no_text: List[str] = []     # si aprono ma non hanno testo (scansioni)
        self.pdf_unreadable: List[str] = []  # pypdf non li legge (rovinati, protetti)
        self.chunks: Dict[str, List[Chunk]] = {}
        self.indexed_files = 0             # i file nell'indice prima di cominciare
        self.kept_chunks = 0               # i chunk dei file che restano come sono
        self.reusable_chunks = 0           # chunk di file nuovi uguali a un file che c'è già
        self.without_data = 0
        self.by_hash: Dict[str, str] = {}  # impronta → un file completo dell'indice che ce l'ha
        self.completed = set()             # file a metà a cui basta aggiungere i chunk che mancano

    @property
    def to_write(self) -> List[Document]:
        return self.new + self.changed + self.half

    @property
    def chunk_total(self) -> int:
        return sum(len(self.chunks[d.metadata["rel_path"]]) for d in self.to_write)

    @property
    def to_compute(self) -> int:
        """I chunk di cui va calcolato l'embedding (gli altri riusano un vettore che c'è)."""
        return self.chunk_total - self.reusable_chunks

    @property
    def nothing(self) -> bool:
        return not (self.to_write or self.touched or self.removed)

    @property
    def pdf_skipped(self) -> Dict[str, List[str]]:
        """v1.19.1 — i PDF non indicizzati, in ordine: {"no_text": [...], "unreadable": [...]}."""
        return {"no_text": sorted(self.pdf_no_text), "unreadable": sorted(self.pdf_unreadable)}

    @property
    def document_count(self) -> int:
        """I documenti dell'indice a lavoro finito: quelli che conterebbe una ricostruzione."""
        return len(self.to_write) + len(self.touched) + self.unchanged + self.empty_docs

    @property
    def file_count(self) -> int:
        """I file con almeno un chunk, a lavoro finito."""
        return len(self.to_write) + len(self.touched) + self.unchanged

    @property
    def counts(self) -> Dict[str, int]:
        return {
            "new": len(self.new), "changed": len(self.changed), "removed": len(self.removed),
            "unchanged": self.unchanged, "touched": len(self.touched), "half": len(self.half),
            "excluded": self.excluded,
        }

    @property
    def mostly_missing(self) -> bool:
        """
        Più della metà dei file dell'indice non si trova più nella cartella.
        v1.19.0 — non contano quelli che sul disco ci sono e sono usciti
        perché esclusi o nascosti: lì non c'è un disco staccato da temere.
        """
        return self.indexed_files > 0 and (len(self.removed) - self.excluded) * 2 > self.indexed_files

    def all_chunks(self) -> List[Chunk]:
        return [c for d in self.to_write for c in self.chunks[d.metadata["rel_path"]]]


def make_plan(collection, adapter, chunker, scan_progress: Callable[[int, int], None] = None) -> Plan:
    """
    Confronta la cartella con l'indice. Apre solo i file nuovi e quelli con
    dimensione o data diverse: di quelli rimasti uguali guarda solo dimensione
    e data. Non scrive niente.
    """
    plan = Plan()
    files, plan.without_data, _ = scan_index(collection, scan_progress)
    plan.indexed_files = len(files)
    if plan.without_data:
        return plan
    for rel_path, item in files.items():
        if not item.half:
            plan.by_hash.setdefault(item.file_hash, rel_path)

    on_disk = adapter.file_stats()
    for rel_path, (file_path, size, mtime_ns) in on_disk.items():
        item = files.get(rel_path)
        if item is not None and not item.half and item.stats == {(size, mtime_ns)}:
            plan.unchanged += 1
            plan.kept_chunks += item.count
            continue
        document = adapter.load_file(file_path)
        if document is None:
            # vuoto o illeggibile: una ricostruzione non lo metterebbe
            if item is not None:
                plan.removed.append(rel_path)
            # v1.19.1 — se è un PDF, l'adapter sa dire perché
            problem = (getattr(adapter, "pdf_problems", None) or {}).get(rel_path)
            if problem == "no_text":
                plan.pdf_no_text.append(rel_path)
            elif problem == "unreadable":
                plan.pdf_unreadable.append(rel_path)
            continue
        document.metadata["rel_path"] = rel_path
        chunks = chunker.chunk_document(document)
        if not chunks:
            plan.empty_docs += 1
            if item is not None:
                plan.removed.append(rel_path)
            continue
        if item is None:
            plan.new.append(document)
            if document.metadata.get("file_hash") in plan.by_hash:
                plan.reusable_chunks += len(chunks)  # rinominato, spostato, o una copia
        elif item.half:
            plan.half.append(document)
            if (item.file_hash == document.metadata.get("file_hash")
                    and item.stats == {(size, mtime_ns)}
                    and item.expected == {len(chunks)}
                    and len(item.indexes) == item.count):
                # il file è quello di quando la scrittura si è interrotta: i
                # chunk che ci sono restano, si scrivono solo quelli che mancano
                plan.completed.add(rel_path)
                plan.kept_chunks += item.count
                chunks = [c for c in chunks if c.chunk_index not in item.indexes]
        elif item.file_hash == document.metadata.get("file_hash"):
            plan.touched.append(document)
            plan.kept_chunks += item.count
            continue
        else:
            plan.changed.append(document)
        plan.chunks[rel_path] = chunks
    # v1.19.0 — i file dell'indice che l'elenco dei file non dà più: spariti
    # dal disco, oppure ancora lì ma ora in una cartella esclusa o nascosti
    root = getattr(adapter, "folder_path", None)
    for rel_path in files:
        if rel_path in on_disk:
            continue
        plan.removed.append(rel_path)
        try:
            if root and (Path(root) / rel_path).is_file():
                plan.excluded += 1
        except OSError:
            pass
    return plan


class Outcome:
    """Che cosa ha fatto apply_plan."""

    def __init__(self):
        self.files_done = 0     # file scritti per intero (si aggiorna a ogni blocco)
        self.computed = 0       # chunk con l'embedding calcolato
        self.reused = 0         # chunk scritti riusando un vettore che c'era già
        self.seconds = 0.0      # embedding e scrittura dei chunk calcolati
        self.over_added = 0     # chunk oltre il limite dell'embedder fra quelli scritti
        self.over_removed = 0   # e fra quelli tolti (file cambiati o spariti)
        self.over_known = True  # False se il conto non si è potuto fare
        self.token_limit: Optional[int] = None


def _groups(documents: List[Document], chunks: Dict[str, List[Chunk]], size: int):
    group, weight = [], 0
    for document in documents:
        n = len(chunks[document.metadata["rel_path"]])
        if group and weight + n > size:
            yield group
            group, weight = [], 0
        group.append(document)
        weight += n
    if group:
        yield group


def _slices(items: List[Any], size: int):
    for start in range(0, len(items), size):
        yield items[start:start + size]


def _where(rel_paths: List[str]) -> Dict[str, Any]:
    return {"rel_path": rel_paths[0]} if len(rel_paths) == 1 else {"rel_path": {"$in": list(rel_paths)}}


def _count_over(helper, texts: List[str], outcome: Outcome) -> int:
    if helper is None or not texts or not outcome.over_known:
        return 0
    try:
        over, limit = helper.count_over_limit(texts)
        outcome.token_limit = limit
        return int(over)
    except Exception as e:  # noqa: BLE001 - il conto è un'informazione in più
        print(f"⚠️ Chunk oltre il limite dell'embedder non contati: {e}")
        outcome.over_known = False
        return 0


def count_over_in_collection(collection, helper):
    """
    (chunk oltre il limite, limite) contati su TUTTI i chunk della raccolta,
    leggendo i testi a pagine. Serve quando il conto tenuto strada facendo
    non è affidabile (una ripresa). (None, None) se non si può contare.
    """
    if helper is None:
        return None, None
    over, limit, offset, total = 0, None, 0, collection.count()
    try:
        while offset < total:
            texts = collection.get(include=["documents"], limit=SCAN_PAGE, offset=offset).get("documents") or []
            if not texts:
                break
            page_over, limit = helper.count_over_limit(list(texts))
            over += int(page_over)
            offset += len(texts)
        if limit is None:
            _, limit = helper.count_over_limit([""])
        return over, limit
    except Exception as e:  # noqa: BLE001
        print(f"⚠️ Chunk oltre il limite dell'embedder non contati: {e}")
        return None, None


def _delete_files(collection, rel_paths: List[str], helper, outcome: Outcome, count_over: bool):
    """Toglie tutti i chunk di questi file, per rel_path (gli ID vecchi e nuovi insieme)."""
    for part in _slices(rel_paths, DELETE_SLICE):
        if count_over:
            texts = collection.get(where=_where(part), include=["documents"]).get("documents") or []
            outcome.over_removed += _count_over(helper, list(texts), outcome)
        collection.delete(where=_where(part))


def _reusable_vectors(collection, group: List[Document], plan: Plan) -> Dict[str, Any]:
    """
    Per i file nuovi che hanno la stessa impronta di un file che nell'indice
    c'è già (un file rinominato o spostato, o una copia): {testo del chunk:
    vettore}. Stesso contenuto e stessi parametri danno gli stessi chunk, e
    il vettore dipende solo dal testo.
    """
    vectors: Dict[str, Any] = {}
    sources = {
        plan.by_hash[d.metadata.get("file_hash")]
        for d in group
        if d.metadata.get("file_hash") in plan.by_hash
        and plan.by_hash[d.metadata.get("file_hash")] != d.metadata["rel_path"]
    }
    for rel_path in sources:
        try:
            got = collection.get(where={"rel_path": rel_path}, include=["documents", "embeddings"])
        except Exception as e:  # noqa: BLE001 - se non si riesce, si ricalcola
            print(f"⚠️ Vettori di «{rel_path}» non riusati: {e}")
            continue
        texts, embeddings = got.get("documents"), got.get("embeddings")
        if texts is None or embeddings is None:
            continue
        for text, vector in zip(texts, embeddings):
            vectors[text] = vector.tolist() if hasattr(vector, "tolist") else vector
    return vectors


def apply_plan(
    collection,
    plan: Plan,
    helper,
    batch_size: int = 32,
    progress_callback: Callable[[str, float], None] = None,
    on_progress: Callable[[Outcome], None] = None,
    subtract_over: bool = True,
) -> Outcome:
    """
    Scrive nell'indice quello che il piano dice. Nell'ordine:
      1. i file da scrivere (nuovi, cambiati, a metà), a gruppi: di ogni
         gruppo si tolgono i chunk vecchi e si scrivono i nuovi, a blocchi da
         `batch_size` ordinati dal chunk più lungo al più corto;
      2. i file toccati senza cambiare contenuto: solo i dati;
      3. i file spariti: si tolgono per ultimi, così un file rinominato può
         ancora prestare i suoi vettori.
    Se viene interrotto, quello che ha scritto resta; il file che era a metà
    si riconosce al giro dopo (vedi IndexedFile.half). `on_progress` viene
    chiamata dopo ogni blocco scritto, per registrare a che punto si è.

    Gli errori di ChromaDB e dell'embedder non li ferma: li gestisce chi chiama.
    """
    outcome = Outcome()
    replaced = {d.metadata["rel_path"] for d in plan.changed}
    halves = {d.metadata["rel_path"] for d in plan.half}
    total = plan.chunk_total
    all_chunks = plan.all_chunks()
    total_chars = sum(len(c.text) for c in all_chunks) or 1
    done = done_chars = 0
    started = time.monotonic()

    for group in _groups(plan.to_write, plan.chunks, GROUP_CHUNKS):
        rel_paths = [d.metadata["rel_path"] for d in group]
        vectors = _reusable_vectors(collection, group, plan) if helper is not None else {}
        # via i chunk vecchi dei file cambiati (dei file a metà il conto degli
        # «oltre il limite» non si sa a che versione si riferisce: non si toglie)
        old_changed = [r for r in rel_paths if r in replaced]
        old_halves = [r for r in rel_paths if r in halves and r not in plan.completed]
        if old_changed:
            _delete_files(collection, old_changed, helper, outcome, subtract_over)
        if old_halves:
            _delete_files(collection, old_halves, helper, outcome, False)

        chunks = [c for r in rel_paths for c in plan.chunks[r]]
        chunks.sort(key=lambda c: len(c.text), reverse=True)
        missing_of = {r: len(plan.chunks[r]) for r in rel_paths}
        for batch in _slices(chunks, batch_size):
            texts = [c.text for c in batch]
            add_kwargs = {
                "ids": [c.id for c in batch],
                "documents": texts,
                "metadatas": [c.to_dict() for c in batch],
            }
            batch_started = time.monotonic()
            fresh = len(batch)
            if helper is not None:
                missing = [t for t in texts if t not in vectors]
                computed = dict(zip(missing, helper.encode_passages(missing))) if missing else {}
                add_kwargs["embeddings"] = [
                    computed[t] if t in computed else vectors[t] for t in texts
                ]
                fresh = len(missing)
            # senza helper ChromaDB usa la sua funzione degli embedding
            collection.add(**add_kwargs)
            if fresh:
                outcome.seconds += time.monotonic() - batch_started
            outcome.computed += fresh
            outcome.reused += len(batch) - fresh
            done += len(batch)
            done_chars += sum(len(t) for t in texts)
            for chunk in batch:
                rel_path = chunk.document.metadata["rel_path"]
                missing_of[rel_path] -= 1
                if missing_of[rel_path] == 0:
                    outcome.files_done += 1
            if on_progress:
                on_progress(outcome)
            if progress_callback:
                status = f"🧮 Embedding: {done}/{total} chunk"
                if done < total:
                    elapsed = time.monotonic() - started
                    remaining = elapsed / max(done_chars, 1) * (total_chars - done_chars)
                    status += f" · mancano {format_remaining(remaining)}"
                progress_callback(status, done / max(total, 1))
        outcome.over_added += _count_over(helper, [c.text for c in chunks], outcome)

    for document in plan.touched:
        rel_path = document.metadata["rel_path"]
        got = collection.get(where={"rel_path": rel_path}, include=["metadatas"])
        if not got.get("ids"):
            continue
        fresh_meta = {k: document.metadata[k] for k in ("file_size", "file_mtime_ns") if k in document.metadata}
        collection.update(
            ids=got["ids"],
            metadatas=[{**(meta or {}), **fresh_meta} for meta in got["metadatas"]],
        )

    if plan.removed:
        _delete_files(collection, plan.removed, helper, outcome, subtract_over)
    return outcome
