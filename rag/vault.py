# rag/vault.py
# DeepAiUG v1.13.0 - F3 Vault Support
# ============================================================================
# Riconoscimento automatico vault Obsidian, LogSeq, Notion Export.
# Filtro file per tipo vault, parser .canvas.
# v1.19.0 — i nascosti non si indicizzano (is_hidden, in list_files).
# (v1.18.0 — l'aggiornamento dei soli file cambiati sta in rag/incremental.py:
# get_files_to_update, che guardava solo la data e che nessuno chiamava, non c'è più.)
# ============================================================================

import json
from pathlib import Path

from config.constants import VAULT_TYPES


def detect_vault_type(folder_path: str) -> dict:
    """
    Rileva automaticamente il tipo di vault.
    Controlla la struttura della cartella e ritorna
    il dizionario corrispondente da VAULT_TYPES.
    """
    path = Path(folder_path)

    if (path / '.obsidian').is_dir():
        return {**VAULT_TYPES['obsidian'], 'type': 'obsidian'}

    if (path / 'logseq').is_dir():
        return {**VAULT_TYPES['logseq'], 'type': 'logseq'}

    if list(path.glob('_index*.csv')):
        return {**VAULT_TYPES['notion'], 'type': 'notion'}

    return {**VAULT_TYPES['folder'], 'type': 'folder'}


def is_excluded(file_path, root, patterns) -> bool:
    """
    v1.16.1 — True se il file sta sotto una delle cartelle escluse.

    Il pattern («.obsidian», «templates», «logseq/bak») si confronta con le
    cartelle del percorso RELATIVO al vault, pezzo per pezzo: «templates»
    toglie vault/templates/ e vault/progetti/templates/, ma non un vault che
    sta dentro una cartella chiamata «templates», né «miei_templates/».
    """
    try:
        parts = Path(file_path).relative_to(root).parts
    except ValueError:
        parts = Path(file_path).parts
    for pat in patterns or []:
        pat_parts = tuple(p for p in str(pat).replace("\\", "/").split("/") if p)
        n = len(pat_parts)
        if not n:
            continue
        for i in range(len(parts) - n + 1):
            if tuple(parts[i:i + n]) == pat_parts:
                return True
    return False


def default_exclusions(folder_path: str, vault_type: str = None) -> list:
    """
    v1.19.0 — Le esclusioni di serie di una cartella: quelle del tipo di vault
    riconosciuto (VAULT_TYPES), più quelle del tipo scelto a mano nel
    pannello, se è un altro. È quello che il campo «Cartelle escluse» propone
    per una sorgente che non ha ancora un indice.
    """
    patterns = list(detect_vault_type(folder_path).get('exclude_patterns', []))
    for pat in (VAULT_TYPES.get(vault_type) or {}).get('exclude_patterns', []):
        if pat not in patterns:
            patterns.append(pat)
    return patterns


def exclusion_patterns(folder_path: str, configured=None) -> list:
    """
    Le esclusioni che valgono per una cartella.

    v1.19.0 — se chi chiama dà un elenco (anche vuoto) vale QUELLO, così
    com'è: è l'elenco scritto nel campo «Cartelle escluse», o quello
    registrato con l'indice, e una voce di serie tolta a mano resta tolta.
    Se non dà niente (None: una sorgente di wiki_sources.yaml, un adapter
    costruito senza esclusioni) valgono quelle di serie del tipo di vault
    riconosciuto, come dalla 1.16.1. Fino alla 1.18.1 quelle di serie si
    aggiungevano sempre.
    """
    if configured is None:
        return default_exclusions(folder_path)
    patterns = []
    for pat in configured:
        if pat not in patterns:
            patterns.append(pat)
    return patterns


# v1.19.0 — il campo «Cartelle escluse»: una cartella per riga
_WILDCARDS = ("*", "?")


def exclusions_text(patterns) -> str:
    """L'elenco come si mostra nel campo: una voce per riga, così com'è registrata."""
    return "\n".join(str(p) for p in patterns or [])


def parse_exclusions(text: str):
    """
    v1.19.0 — Legge il campo «Cartelle escluse»: (elenco, errori).

    Ogni riga è il nome di una cartella o un pezzo di percorso relativo alla
    sorgente («_demo», «Excalidraw», «logseq/bak»), che is_excluded confronta
    pezzo per pezzo. Si rifiutano, dicendo la riga: le righe vuote, i
    percorsi assoluti, «..» (e «.»), i doppioni e i caratteri jolly, che non
    ci sono. Un campo tutto vuoto vuol dire «nessuna cartella esclusa». Se
    c'è anche un solo errore l'elenco non si usa.
    """
    lines = str(text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    while lines and not lines[-1].strip():
        lines.pop()  # gli «a capo» in fondo non sono righe
    patterns, errors = [], []
    for number, raw in enumerate(lines, 1):
        line = raw.strip()
        where = f"riga {number}"
        if not line:
            errors.append(f"{where}: è vuota (toglila)")
            continue
        shown = f"{where}, «{line}»"
        normal = line.replace("\\", "/")
        if normal.startswith(("/", "~")) or (len(normal) > 1 and normal[1] == ":"):
            errors.append(f"{shown}: è un percorso assoluto; scrivi il nome della cartella "
                          f"o il percorso a partire dalla sorgente")
            continue
        parts = [p for p in normal.split("/") if p]
        if any(p in ("..", ".") for p in parts):
            errors.append(f"{shown}: «..» e «.» non si possono usare; scrivi il percorso "
                          f"a partire dalla sorgente")
            continue
        if any(w in normal for w in _WILDCARDS):
            errors.append(f"{shown}: i caratteri jolly (* e ?) non ci sono; scrivi il nome "
                          f"della cartella per intero")
            continue
        pattern = "/".join(parts)
        if pattern in patterns:
            errors.append(f"{shown}: c'è già (doppione)")
            continue
        patterns.append(pattern)
    return patterns, errors


def is_hidden(file_path, root) -> bool:
    """
    v1.19.0 — True se il nome del file, o di una cartella del suo percorso
    RELATIVO alla sorgente, comincia con il punto («.claude/nota.md»,
    «progetti/.bozze/x.md», «.nascosto.md»). La sorgente stessa può stare
    dentro una cartella nascosta (~/.config/qualcosa): conta solo quello che
    c'è sotto di lei.
    """
    try:
        parts = Path(file_path).relative_to(root).parts
    except ValueError:
        parts = Path(file_path).parts[-1:]
    return any(part.startswith(".") for part in parts)


def list_files(folder_path: str, extensions, recursive: bool = True, patterns=None) -> list:
    """
    v1.16.1 — I file da indicizzare, in un posto solo: lo usano il conteggio
    del pannello, la stima del tempo, LocalFolderAdapter e «Aggiorna».

    v1.19.0 — le cartelle e i file nascosti (nome che comincia con il punto,
    nel percorso relativo alla sorgente) non entrano mai. Non è una voce
    dell'elenco delle esclusioni e non si può spegnere.
    """
    root = Path(folder_path)
    glob_fn = root.rglob if recursive else root.glob
    seen, files = set(), []
    for ext in extensions:
        for f in glob_fn(f'*{ext}'):
            if f in seen or not f.is_file() or is_hidden(f, root) or is_excluded(f, root, patterns):
                continue
            seen.add(f)
            files.append(f)
    return sorted(files)


def scan_vault_files(folder_path: str, vault_info: dict) -> list:
    """
    Restituisce la lista dei Path da indicizzare,
    filtrata per estensione e pattern di esclusione.
    """
    return list_files(
        folder_path,
        vault_info['include_ext'],
        recursive=True,
        patterns=exclusion_patterns(
            folder_path,
            default_exclusions(folder_path) + list(vault_info.get('exclude_patterns') or []),
        ),
    )


def parse_canvas_file(filepath: Path) -> str:
    """
    Estrae il testo dai nodi di un file .canvas di Obsidian.
    I canvas sono JSON — i nodi 'text' contengono markdown.
    """
    try:
        data = json.loads(filepath.read_text(encoding='utf-8'))
        testi = []
        for node in data.get('nodes', []):
            if node.get('type') == 'text':
                testi.append(node.get('text', '').strip())
            elif node.get('type') == 'file':
                testi.append(f"[File collegato: {node.get('file', '')}]")
        return '\n\n'.join(t for t in testi if t)
    except Exception:
        return ''
