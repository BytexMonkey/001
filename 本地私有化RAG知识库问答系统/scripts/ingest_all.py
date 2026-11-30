"""批量入库 data/raw 下所有支持格式的文档，并统计切片与耗时。

运行：
    conda run -n rag-kb python scripts/ingest_all.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tqdm import tqdm

from app import config
from app.store import ingest_file

SUFFIXES = {".txt", ".docx", ".pdf"}


def main() -> None:
    raw = config.RAW_DIR
    files = sorted(f for f in raw.rglob("*") if f.suffix.lower() in SUFFIXES)
    total_chunks = 0
    t0 = time.time()
    for f in tqdm(files, desc="入库"):
        total_chunks += ingest_file(f)
    dt = time.time() - t0
    print(f"文件数: {len(files)}")
    print(f"总切片: {total_chunks}")
    print(f"耗时: {dt:.1f}s（{len(files) / dt:.1f} 文件/s，{total_chunks / dt:.1f} 切片/s）")


if __name__ == "__main__":
    main()
