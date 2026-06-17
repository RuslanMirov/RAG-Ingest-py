#!/usr/bin/env python3
"""CLI: convert PDF/HTML/DOCX/TXT/MD into RAG-ready chunks (JSONL)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from rag_ingest import ingest_file

SUPPORTED = {".pdf", ".docx", ".html", ".htm", ".txt", ".md", ".markdown", ".pptx", ".eml"}


def expand_inputs(inputs: list[str]) -> list[Path]:
    files: list[Path] = []
    for inp in inputs:
        p = Path(inp)
        if p.is_dir():
            files += [f for f in p.iterdir() if f.suffix.lower() in SUPPORTED]
        elif p.suffix.lower() in SUPPORTED:
            files.append(p)
    return files


def main() -> None:
    ap = argparse.ArgumentParser(
        prog="rag-ingest",
        description="Convert PDF, HTML, DOCX, TXT/MD into RAG-ready chunks (JSONL)",
    )
    ap.add_argument("inputs", nargs="+", help="files or directories to ingest")
    ap.add_argument("-o", "--out", default="chunks.jsonl", help="output JSONL file")
    ap.add_argument("-m", "--max-tokens", type=int, default=512)
    ap.add_argument("-l", "--overlap", type=int, default=64)
    args = ap.parse_args()

    files = expand_inputs(args.inputs)
    if not files:
        print("No supported files found.", file=sys.stderr)
        sys.exit(1)

    total = 0
    with open(args.out, "w", encoding="utf-8") as fh:
        for f in files:
            try:
                records = ingest_file(
                    str(f), max_tokens=args.max_tokens, overlap=args.overlap
                )
                for r in records:
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
                total += len(records)
                print(f"\u2713 {f.name} \u2192 {len(records)} chunks")
            except Exception as e:  # noqa: BLE001
                print(f"\u2717 {f.name}: {e}", file=sys.stderr)

    print(f"\nDone. {total} chunks written to {args.out}")


if __name__ == "__main__":
    main()
