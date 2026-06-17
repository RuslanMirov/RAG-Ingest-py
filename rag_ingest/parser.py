"""Extract clean plain text + metadata from documents.

Routing:
  .pdf            -> PyMuPDF (local, fast: text + tables + metadata)
  .docx/.html/... -> Unstructured (partition + clean)
  .txt/.md        -> raw read
"""
from __future__ import annotations

import re
from pathlib import Path


def parse_file(file_path: str) -> dict:
    path = Path(file_path)
    ext = path.suffix.lower()

    if ext == ".pdf":
        return _parse_pdf(path)
    if ext in {".txt", ".md", ".markdown"}:
        return _parse_text(path)
    # docx, html, htm, eml, pptx, etc. via Unstructured
    return _parse_unstructured(path)


def _parse_pdf(path: Path) -> dict:
    import fitz  # PyMuPDF

    parts: list[str] = []
    with fitz.open(path) as doc:
        for page in doc:
            text = page.get_text("text")
            # Append any detected tables as tab-separated rows.
            try:
                for tbl in page.find_tables().tables:
                    rows = ["\t".join(c or "" for c in row) for row in tbl.extract()]
                    if rows:
                        text += "\n\n" + "\n".join(rows)
            except Exception:
                pass
            if text.strip():
                parts.append(text)
    return {
        "source": path.name,
        "type": "pdf",
        "parser": "pymupdf",
        "text": _clean("\n\n".join(parts)),
    }


def _parse_unstructured(path: Path) -> dict:
    ext = path.suffix.lower()
    # Prefer Unstructured (per-type partitioner). If it tries to pull models
    # (spaCy/NLTK) that aren't available offline, fall back to lightweight
    # free libraries that need no downloads.
    try:
        if ext == ".docx":
            from unstructured.partition.docx import partition_docx as _part
        elif ext in {".html", ".htm"}:
            from unstructured.partition.html import partition_html as _part
        elif ext == ".pptx":
            from unstructured.partition.pptx import partition_pptx as _part
        elif ext == ".eml":
            from unstructured.partition.email import partition_email as _part
        else:
            from unstructured.partition.auto import partition as _part

        elements = _part(filename=str(path))
        text = "\n\n".join(el.text for el in elements if getattr(el, "text", "").strip())
        parser = "unstructured"
    except Exception:  # noqa: BLE001
        text, parser = _fallback_parse(path, ext)

    return {
        "source": path.name,
        "type": ext.lstrip("."),
        "parser": parser,
        "text": _clean(text),
    }


def _fallback_parse(path: Path, ext: str) -> tuple[str, str]:
    if ext == ".docx":
        from docx import Document

        doc = Document(str(path))
        return (
            "\n\n".join(p.text for p in doc.paragraphs if p.text.strip()),
            "python-docx",
        )
    if ext in {".html", ".htm"}:
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(
            path.read_text(encoding="utf-8", errors="replace"), "html.parser"
        )
        for tag in soup(["script", "style", "noscript", "nav", "footer", "header"]):
            tag.decompose()
        return soup.get_text(separator="\n\n"), "beautifulsoup"
    return path.read_text(encoding="utf-8", errors="replace"), "raw"


def _parse_text(path: Path) -> dict:
    return {
        "source": path.name,
        "type": "text",
        "parser": "raw",
        "text": _clean(path.read_text(encoding="utf-8", errors="replace")),
    }


def _clean(s: str) -> str:
    s = s.replace("\r\n", "\n")
    s = re.sub(r"[ \t]+\n", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()
