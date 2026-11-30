"""切片策略：语义段落优先，字符长度兜底，并带相邻重叠区。"""
from __future__ import annotations

import re

from . import config


_SENT_SPLIT = re.compile(r"(?<=[。！？；.!?])\s*")


def _split_sentences(text: str) -> list[str]:
    parts = [p.strip() for p in _SENT_SPLIT.split(text) if p.strip()]
    return parts or [text]


def _split_long(text: str, size: int) -> list[str]:
    """超长段落兜底：先按句子拼，再硬切字符。"""
    sents = _split_sentences(text)
    chunks: list[str] = []
    buf = ""
    for s in sents:
        if len(buf) + len(s) + 1 <= size:
            buf = f"{buf} {s}".strip()
        else:
            if buf:
                chunks.append(buf)
            buf = s
            while len(buf) > size:
                chunks.append(buf[:size])
                buf = buf[size:]
    if buf:
        chunks.append(buf)
    return chunks


def chunk_blocks(
    blocks: list[dict],
    size: int | None = None,
    overlap: int | None = None,
) -> list[dict]:
    """把文档段落块按语义合并成切片。

    做法：优先把整段塞进当前切片；塞不下时另起新切片，并用上一段尾部作为重叠开头。
    单段超过 size 时走 _split_long 兜底。
    """
    size = size or config.CHUNK_SIZE
    overlap = overlap if overlap is not None else config.CHUNK_OVERLAP
    chunks: list[dict] = []
    current: list[str] = []
    cur_len = 0
    current_meta: dict = {}

    def flush():
        nonlocal current, cur_len
        if not current:
            return
        text = " ".join(current)
        chunks.append({"text": text, "source": current_meta.get("source", ""),
                       "page": current_meta.get("page")})
        current = []
        cur_len = 0

    for block in blocks:
        btext = block["text"]
        blen = len(btext)
        source = block.get("source", "")
        page = block.get("page")

        if not current:
            current_meta = {"source": source, "page": page}

        if blen >= size:
            flush()
            for piece in _split_long(btext, size):
                chunks.append({"text": piece, "source": source, "page": page})
            continue

        if cur_len + blen + 1 > size:
            flush()
            current_meta = {"source": source, "page": page}
            # 重叠：新切片以"上一段尾部"开头
            if overlap > 0 and chunks:
                tail = chunks[-1]["text"][-overlap:]
                current = [tail]
                cur_len = len(tail)
            current.append(btext)
            cur_len += blen + 1
        else:
            current.append(btext)
            cur_len += blen + 1

    flush()
    return chunks
