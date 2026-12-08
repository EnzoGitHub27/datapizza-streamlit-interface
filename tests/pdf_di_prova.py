# tests/pdf_di_prova.py
# DeepAiUG v1.19.1 — giro 17: i PDF di prova, costruiti nel test.
# ============================================================================
# Quattro tipi, piccoli e senza dipendenze nuove:
#   - con il testo: un PDF scritto a mano, una pagina con una riga di testo;
#   - di soli spazi: lo stesso, ma la riga è fatta di spazi;
#   - una «scansione»: una pagina che contiene solo un'immagine (Pillow, che
#     è già fra le dipendenze: requirements.txt);
#   - rovinato: un file .pdf con dentro testo qualsiasi.
# ============================================================================

from pathlib import Path


def _pdf_bytes(text: str) -> bytes:
    """Un PDF di una pagina con `text` scritto in Helvetica: oggetti e tabella xref fatti a mano."""
    escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = f"BT /F1 12 Tf 72 720 Td ({escaped}) Tj ET".encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n".encode() + body + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode() + b"0000000000 65535 f \n"
    for offset in offsets:
        out += f"{offset:010d} 00000 n \n".encode()
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(out)


def _write(path: Path, data: bytes) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def pdf_con_testo(path, text: str = "Verbale di collaudo 4471: parola zaffiroquarantadue.") -> Path:
    return _write(path, _pdf_bytes(text))


def pdf_soli_spazi(path) -> Path:
    return _write(path, _pdf_bytes("        "))


def pdf_scansione(path, shade: int = 200) -> Path:
    """Una pagina che è solo un'immagine: come esce da uno scanner, senza testo dentro."""
    from PIL import Image

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("L", (60, 80), shade).save(str(path), "PDF", resolution=72.0)
    return path


def pdf_rovinato(path) -> Path:
    return _write(path, "Questo non è un PDF: è testo qualsiasi con l'estensione sbagliata.\n".encode("utf-8"))
