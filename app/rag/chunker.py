"""文档切片：语义段落优先，超长段落按字符兜底，相邻块带重叠区。"""

import re


def split_text(text: str, chunk_size: int = 800, overlap: int = 120) -> list[str]:
    text = re.sub(r"\r\n?", "\n", text).strip()
    if not text:
        return []

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]

    base_chunks: list[str] = []
    buf = ""
    for para in paragraphs:
        # 超长段落按字符切
        if len(para) > chunk_size:
            if buf:
                base_chunks.append(buf)
                buf = ""
            for i in range(0, len(para), chunk_size):
                base_chunks.append(para[i : i + chunk_size])
            continue
        if len(buf) + len(para) + 1 <= chunk_size:
            buf = f"{buf}\n{para}".strip()
        else:
            base_chunks.append(buf)
            buf = para
    if buf:
        base_chunks.append(buf)

    if overlap <= 0 or len(base_chunks) <= 1:
        return base_chunks

    result = [base_chunks[0]]
    for chunk in base_chunks[1:]:
        result.append(result[-1][-overlap:] + "\n" + chunk)
    return result
