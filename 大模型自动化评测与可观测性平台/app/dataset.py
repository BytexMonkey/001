"""评测集加载与校验：JSONL 格式，每行一条样本。"""
from __future__ import annotations

import json
from pathlib import Path

from . import config

REQUIRED = ["id", "question", "reference_answer", "grounded"]


def load_dataset(path: str | Path | None = None) -> list[dict]:
    path = Path(path) if path else config.DATASET_DIR / "demo_eval.jsonl"
    items: list[dict] = []
    with open(path, encoding="utf-8") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            missing = [k for k in REQUIRED if k not in obj]
            if missing:
                raise ValueError(f"评测集第 {lineno} 行缺少字段: {missing}")
            items.append(obj)
    return items
