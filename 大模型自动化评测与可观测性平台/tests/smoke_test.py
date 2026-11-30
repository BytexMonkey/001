"""端到端冒烟测试：HTTP 模式 + 3 条样本 + 单次评审，落库 SQLite（需 RAG 服务在 8000 端口运行）。"""
from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ["JUDGE_MODEL"] = "qwen2.5:7b"
os.environ["JUDGE_SAMPLES"] = "1"
os.environ["RAG_EVAL_DB_URL"] = "sqlite:///" + str(ROOT / "data" / "smoke.db")

from app.dataset import load_dataset  # noqa: E402
from app.runner import run_evaluation  # noqa: E402


def main() -> None:
    items = load_dataset()[:3]
    summary = asyncio.run(
        run_evaluation(
            items,
            candidate_model="qwen2.5:7b",
            judge_model="qwen2.5:7b",
            samples=1,
            version_name="smoke-v1",
        )
    )
    assert summary["n_items"] == 3, summary["n_items"]
    assert summary["weighted_total"] is not None
    print("冒烟测试通过")
    print("维度均值:", summary["means"])
    print("加权总分:", summary["weighted_total"])
    print("一致性:", summary["consistency"])
    print("用量:", summary["usage"])


if __name__ == "__main__":
    main()
