"""Lectura de documentos y división en fragmentos (chunks).

Se separa de ingest.py para poder probarlo sin servicios externos.
"""
import re
from pathlib import Path

from pypdf import PdfReader

SUPPORTED = {".pdf", ".md", ".txt"}


def read_document(path: Path) -> str:
    """Extrae el texto plano de un PDF, Markdown o TXT."""
    if path.suffix.lower() == ".pdf":
        reader = PdfReader(str(path))
        return "\n\n".join(page.extract_text() or "" for page in reader.pages)
    return path.read_text(encoding="utf-8")


def chunk_text(text: str, max_chars: int = 1500, overlap: int = 200) -> list[str]:
    """Divide el texto en fragmentos de hasta `max_chars` caracteres.

    - Respeta los párrafos siempre que puede (no corta una idea a la mitad).
    - Repite los últimos `overlap` caracteres del fragmento anterior al inicio
      del siguiente, para no perder contexto en los bordes.
    """
    if overlap >= max_chars:
        raise ValueError("overlap debe ser menor que max_chars")

    paragraphs = [re.sub(r"[ \t]+", " ", p).strip() for p in re.split(r"\n\s*\n", text)]
    paragraphs = [p for p in paragraphs if p]

    pieces: list[str] = []
    for p in paragraphs:
        if len(p) <= max_chars:
            pieces.append(p)
        else:  # párrafo demasiado largo: se corta en trozos con solapamiento
            step = max_chars - overlap
            pieces.extend(p[i : i + max_chars] for i in range(0, len(p), step))

    chunks: list[str] = []
    current = ""
    for piece in pieces:
        if not current:
            current = piece
        elif len(current) + 2 + len(piece) <= max_chars:
            current = f"{current}\n\n{piece}"
        else:
            chunks.append(current)
            tail = current[-overlap:] if overlap else ""
            if tail and len(tail) + 2 + len(piece) <= max_chars:
                current = f"{tail}\n\n{piece}"
            else:
                current = piece
    if current:
        chunks.append(current)
    return chunks


def load_chunks(docs_dir: str, max_chars: int, overlap: int) -> list[dict]:
    """Lee todos los documentos de una carpeta y devuelve sus chunks con metadatos."""
    results: list[dict] = []
    for path in sorted(Path(docs_dir).rglob("*")):
        if path.suffix.lower() not in SUPPORTED:
            continue
        text = read_document(path)
        for i, chunk in enumerate(chunk_text(text, max_chars, overlap)):
            results.append({"text": chunk, "source": path.name, "chunk_index": i})
    return results
