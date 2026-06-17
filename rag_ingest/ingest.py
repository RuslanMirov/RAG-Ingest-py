"""Full pipeline: file -> clean text -> chunks -> RAG records."""
from __future__ import annotations

import hashlib

from .chunker import chunk_text
from .parser import parse_file


def ingest_file(file_path: str, max_tokens: int = 512, overlap: int = 64) -> list[dict]:
    doc = parse_file(file_path)
    chunks = chunk_text(doc["text"], max_tokens=max_tokens, overlap=overlap)

    records = []
    for c in chunks:
        rid = hashlib.sha256(
            f"{doc['source']}:{c['index']}:{c['text']}".encode("utf-8")
        ).hexdigest()[:32]
        records.append(
            {
                "id": rid,
                "content": c["text"],
                "metadata": {
                    "source": doc["source"],
                    "type": doc["type"],
                    "parser": doc["parser"],
                    "chunk_index": c["index"],
                    "tokens": c["tokens"],
                },
            }
        )
    return records
