"""Token-aware recursive chunker with overlap.

Splits paragraph -> sentence -> hard token cut so chunks stay
semantically coherent while respecting a max token budget.
"""
from __future__ import annotations

import re

# tiktoken gives true GPT token counts but must download its BPE file once.
# If it's unavailable (offline / blocked), fall back to a deterministic
# word+punctuation tokenizer so the pipeline still runs everywhere.
try:
    import tiktoken

    _ENC = tiktoken.get_encoding("cl100k_base")
    _HAVE_TIKTOKEN = True
except Exception:  # noqa: BLE001
    _ENC = None
    _HAVE_TIKTOKEN = False

_WORD_RE = re.compile(r"\w+|[^\w\s]")


def _encode(s: str):
    if _HAVE_TIKTOKEN:
        return _ENC.encode(s)
    return _WORD_RE.findall(s)


def _decode(tokens) -> str:
    if _HAVE_TIKTOKEN:
        return _ENC.decode(tokens)
    return " ".join(tokens)


def _count(s: str) -> int:
    return len(_encode(s))


def chunk_text(text: str, max_tokens: int = 512, overlap: int = 64) -> list[dict]:
    paragraphs = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]

    units: list[str] = []
    for p in paragraphs:
        if _count(p) <= max_tokens:
            units.append(p)
        else:
            for s in _split_sentences(p):
                if _count(s) <= max_tokens:
                    units.append(s)
                else:
                    units.extend(_hard_split(s, max_tokens))

    # Greedily pack units under the budget.
    chunks: list[str] = []
    buf: list[str] = []
    buf_tokens = 0
    for u in units:
        t = _count(u)
        if buf_tokens + t > max_tokens and buf:
            chunks.append("\n\n".join(buf))
            buf, buf_tokens = [], 0
        buf.append(u)
        buf_tokens += t
    if buf:
        chunks.append("\n\n".join(buf))

    chunks = _apply_overlap(chunks, overlap)
    return [
        {"text": c, "tokens": _count(c), "index": i} for i, c in enumerate(chunks)
    ]


def _apply_overlap(chunks: list[str], overlap: int) -> list[str]:
    if overlap <= 0 or len(chunks) < 2:
        return chunks
    out = [chunks[0]]
    for i in range(1, len(chunks)):
        prev = _encode(chunks[i - 1])
        tail = _decode(prev[-overlap:])
        out.append(f"{tail}\n\n{chunks[i]}")
    return out


def _hard_split(text: str, max_tokens: int) -> list[str]:
    toks = _encode(text)
    return [
        _decode(toks[i : i + max_tokens]) for i in range(0, len(toks), max_tokens)
    ]


def _split_sentences(text: str) -> list[str]:
    parts = re.findall(r"[^.!?]+[.!?]+(?:\s|$)|[^.!?]+$", text)
    return [p.strip() for p in parts if p.strip()] or [text]
