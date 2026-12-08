# rag/chroma_folders.py
# DeepAiUG v1.19.0 - Le cartelle degli indici tolti, per ogni ChromaDB dell'app
# ============================================================================
# ChromaDB 1.4.1 tiene l'indice di ogni raccolta in una cartella dentro quella
# del vectorstore, con il nome (un UUID) del suo segmento «vector» (tabella
# segments di chroma.sqlite3). Quando una raccolta viene tolta la cancella dal
# database ma lascia la cartella sul disco.
#
# La regola (v1.18.1, scritta per rag/vector_store.py; dalla 1.19.0 sta qui
# perché la usa anche la KB Chat, core/kb_chat_indexer.py): si cancella solo
# una cartella che
#   - sta direttamente dentro la cartella del vectorstore,
#   - ha un nome a UUID, minuscolo con i trattini, come lo scrive ChromaDB,
#   - non è un collegamento,
#   - non è il segmento di nessuna raccolta che c'è nel database, riletto in
#     quel momento.
# Se il database non si legge non si cancella niente. Se una cancellazione
# non riesce (su Windows un file ancora aperto non si cancella) si va avanti:
# la cartella resta per «Libera spazio».
#
# Qui non c'è Streamlit e non si apre ChromaDB: solo il disco e una lettura
# (sola lettura) di chroma.sqlite3.
# ============================================================================

import shutil
import sqlite3
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


def db_query(persist_path, sql: str, args=()) -> Optional[List[tuple]]:
    """Una lettura (sola lettura) da chroma.sqlite3; None se non si riesce."""
    db = Path(persist_path) / "chroma.sqlite3"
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


def segment_ids(persist_path, name: str, query: Callable = None) -> List[str]:
    """I segmenti della raccolta `name`: fra questi c'è il nome della cartella del suo indice."""
    query = query or (lambda sql, args=(): db_query(persist_path, sql, args))
    rows = query(
        "SELECT s.id FROM segments s JOIN collections c ON s.collection = c.id WHERE c.name = ?",
        (name,),
    )
    return [str(r[0]) for r in rows or []]


def live_segment_ids(persist_path, query: Callable = None) -> Optional[set]:
    """I segmenti di tutte le raccolte che ci sono (anche le provvisorie); None se non si sa."""
    query = query or (lambda sql, args=(): db_query(persist_path, sql, args))
    rows = query("SELECT id FROM segments")
    return None if rows is None else {str(r[0]).lower() for r in rows}


def is_removable(persist_path, folder: Path, live: Optional[set]) -> bool:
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
        if folder.parent.resolve() != Path(persist_path).resolve():
            return False
    except OSError:
        return False
    return folder.name not in live


def remove_folders(persist_path, names, live: Optional[set]) -> List[str]:
    """
    Cancella le cartelle `names` (nomi di segmenti di una raccolta appena
    tolta) che la regola permette; `live` sono i segmenti vivi, riletti dal
    database DOPO aver tolto la raccolta. Se una non si cancella l'app va
    avanti: lo scrive, e la cartella resta per «Libera spazio». Torna i nomi
    di quelle tolte.
    """
    removed = []
    for name in names or []:
        folder = Path(persist_path) / str(name)
        if not is_removable(persist_path, folder, live):
            continue
        try:
            shutil.rmtree(folder)
            removed.append(folder.name)
        except OSError as e:
            print(f"⚠️ Cartella dell'indice tolto non cancellata (resta per «Libera spazio»): "
                  f"{folder.name}: {e}")
    return removed


def folder_bytes(folder: Path) -> int:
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


def empty_orphans() -> Dict[str, Any]:
    return {"count": 0, "bytes": 0, "names": []}


def find_orphans(persist_path, live: Optional[set]) -> Dict[str, Any]:
    """
    Le cartelle di indici vecchi che nessuna raccolta usa più:
    {"count", "bytes", "names"}. Solo lettura.
    """
    if live is None:
        return empty_orphans()
    try:
        folders = sorted(Path(persist_path).iterdir())
    except OSError:
        return empty_orphans()
    found = [f for f in folders if is_removable(persist_path, f, live)]
    return {
        "count": len(found),
        "bytes": sum(folder_bytes(f) for f in found),
        "names": [f.name for f in found],
    }


def remove_orphans(persist_path, read_live: Callable[[], Optional[set]]) -> Dict[str, int]:
    """
    Cancella le cartelle di find_orphans(). `read_live` rilegge i segmenti
    vivi: lo si chiama a ogni cartella, perché una raccolta può nascere
    intanto. Torna {"count", "bytes", "failed"}.
    """
    result = {"count": 0, "bytes": 0, "failed": 0}
    for name in find_orphans(persist_path, read_live())["names"]:
        folder = Path(persist_path) / name
        if not is_removable(persist_path, folder, read_live()):
            continue
        size = folder_bytes(folder)
        try:
            shutil.rmtree(folder)
            result["count"] += 1
            result["bytes"] += size
        except OSError as e:
            result["failed"] += 1
            print(f"⚠️ Cartella di un indice vecchio non cancellata: {name}: {e}")
    return result


def merge_results(*results: Dict[str, Any]) -> Dict[str, Any]:
    """Somma più conteggi (find_orphans o remove_orphans) in uno: per la riga unica del pannello."""
    total: Dict[str, Any] = {}
    for result in results:
        for key, value in (result or {}).items():
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                continue
            total[key] = total.get(key, 0) + value
    return total
