# tests/conftest.py
# DeepAiUG v1.15.4 — Configurazione comune dei test
# ============================================================================
# I test girano sempre sul processore: sui portatili con GPU non supportate
# dalla build di torch installata (es. MX250) gli embedding falliscono con
# "CUDA error: no kernel image is available", e l'esito dei test non deve
# dipendere dalla scheda video. Va impostato prima di importare torch.
# ============================================================================

import os
import sys
from pathlib import Path

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")

# La radice del repo nel path, così "import core..." funziona da qualsiasi cartella
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pytest


@pytest.fixture(autouse=True)
def _kb_documentale_in_cartella_temporanea(monkeypatch, tmp_path_factory):
    """
    v1.16.3 — Nessun test apre knowledge_base/vectorstore della repo: l'indice
    della Knowledge Base di ogni test sta in una cartella temporanea sua.
    (Un KnowledgeBaseManager() senza percorso, come quello di app.py, finiva
    sull'indice vero.)
    """
    monkeypatch.setattr(
        "rag.vector_store.KNOWLEDGE_BASE_DIR", tmp_path_factory.mktemp("kb_documentale")
    )
