# rag-ingest (Python)

Convert **PDF, HTML, DOCX, TXT/MD** (and PPTX/EML) into **RAG-ready chunks** (JSONL) using only **free / open-source** tools.

## Tools used (all free)
- **PyMuPDF** (`fitz`) — fast local PDF: text, tables, metadata. No cloud, no API key.
- **Unstructured** — clean partition/extraction for DOCX, HTML, PPTX, EML.
- **tiktoken** — token-aware chunking with overlap (optional).

Robustness fallbacks (also free) kick in automatically if a heavier dependency
can't load its NLP models offline:
- **python-docx** for DOCX, **BeautifulSoup** for HTML.
- Word/punctuation tokenizer if tiktoken's BPE file isn't downloadable.

> LlamaParse is intentionally **not** used — it's a paid cloud service. PyMuPDF handles PDFs fully locally for free.

## Setup
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Usage
```bash
# single file
python cli.py report.pdf

# whole folder, custom chunk size
python cli.py ./docs -o chunks.jsonl --max-tokens 512 --overlap 64
```

## Output (JSONL)
```json
{"id":"a1b2…","content":"chunk text…","metadata":{"source":"report.pdf","type":"pdf","parser":"pymupdf","chunk_index":0,"tokens":480}}
```

Each line is ready to embed and upsert into pgvector / Qdrant / etc.

## Use as a library
```python
from rag_ingest import ingest_file
records = ingest_file("report.pdf", max_tokens=512, overlap=64)
```
