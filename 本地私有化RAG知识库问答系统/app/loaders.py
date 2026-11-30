"""多格式文档加载与清洗：PDF / Word / TXT。

面试要点：
- PDF 用 pypdf 按页提取，页眉页脚靠"跨页重复行"启发式去除；
- Word 用 python-docx 按段落提取；
- TXT 用 charset-normalizer 做编码探测，解决 GBK/UTF-8 乱码；
- 去重：规范化空白后做精确去重，保留首次出现顺序。
"""
from __future__ import annotations

import re
from pathlib import Path
from collections import Counter


def _read_txt(path: Path) -> list[str]:
    from charset_normalizer import from_path
    best = from_path(str(path)).best()
    text = str(best) if best else path.read_text(encoding="utf-8", errors="ignore")
    return text.splitlines()


def _read_pdf(path: Path) -> list[str]:
    from pypdf import PdfReader
    reader = PdfReader(str(path))
    pages: list[str] = []
    for page in reader.pages:
        pages.append(page.extract_text() or "")
    return pages


def _read_docx(path: Path) -> list[str]:
    from docx import Document
    doc = Document(str(path))
    return [p.text for p in doc.paragraphs]


def _normalize_line(line: str) -> str:
    # 去掉不可见控制字符，把连续空白压成一个空格
    line = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", line)
    return re.sub(r"\s+", " ", line).strip()


def _clean_lines(lines: list[str]) -> list[str]:
    out: list[str] = []
    for raw in lines:
        norm = _normalize_line(raw)
        if norm and norm not in out:
            out.append(norm)
    return out


def _header_footer_noise(pages: list[str]) -> set[str]:
    """找出页眉页脚噪声行：统计跨页重复出现的短行。"""
    page_lines = [[_normalize_line(l) for l in p.splitlines() if _normalize_line(l)]
                  for p in pages]
    if len(page_lines) < 3:
        return set()

    counter: Counter[str] = Counter()
    for lines in page_lines:
        for line in set(lines):
            counter[line] += 1

    n_pages = len(page_lines)
    noise = set()
    for line, count in counter.items():
        # 出现在超过半数页面、且较短的行，基本是页眉/页脚/页码
        if count >= n_pages * 0.5 and len(line) <= 40:
            noise.add(line)
        # 纯数字行视为页码
        if re.fullmatch(r"\d{1,4}", line):
            noise.add(line)
    return noise


def load_document(path: str | Path) -> list[dict]:
    """加载单个文档，返回带来源与页码的段落块列表。

    返回项：{"text": str, "source": str, "page": int | None}
    """
    path = Path(path)
    suffix = path.suffix.lower()
    source = path.name

    if suffix == ".pdf":
        pages = _read_pdf(path)
        noise = _header_footer_noise(pages)
        blocks: list[dict] = []
        for i, page in enumerate(pages, 1):
            lines = [_normalize_line(l) for l in page.splitlines()
                     if _normalize_line(l)]
            for line in _clean_lines([l for l in lines if l not in noise]):
                blocks.append({"text": line, "source": source, "page": i})
        return blocks

    if suffix == ".docx":
        paras = _read_docx(path)
        return [{"text": t, "source": source, "page": None}
                for t in _clean_lines(paras)]

    if suffix == ".txt":
        lines = _read_txt(path)
        return [{"text": t, "source": source, "page": None}
                for t in _clean_lines(lines)]

    raise ValueError(f"不支持的文件格式: {suffix}")
