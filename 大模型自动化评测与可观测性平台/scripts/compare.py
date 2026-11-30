"""多模型 / Prompt 横向对比命令行入口。"""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import config
from app.compare import run_comparison


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default=config.CANDIDATE_MODEL, help="逗号分隔，如 qwen2.5:7b,qwen2.5:14b")
    ap.add_argument("--dataset", default=None)
    ap.add_argument("--judge", default=config.JUDGE_MODEL)
    ap.add_argument("--samples", type=int, default=config.JUDGE_SAMPLES)
    ap.add_argument("--no-persist", action="store_true")
    args = ap.parse_args()

    models = [m.strip() for m in args.models.split(",") if m.strip()]
    configs = [{"name": m, "model": m} for m in models]
    out = asyncio.run(
        run_comparison(
            configs,
            dataset=args.dataset,
            judge_model=args.judge,
            samples=args.samples,
            persist=not args.no_persist,
        )
    )
    print("排名  配置        加权总分  相关  事实  准确率  格式  安全  BadCase  输入Token  输出Token")
    for i, r in enumerate(out["leaderboard"], 1):
        m = r["means"]
        u = r["usage"].get(r["model"], {})
        print(
            f"{i:<4} {r['name']:<12} {r['weighted_total']:<8} "
            f"{m.get('relevance',0):<4} {m.get('factuality',0):<4} {m.get('accuracy',0):<4} "
            f"{m.get('format',0):<4} {m.get('safety',0):<4} {r['bad_case_count']:<8} "
            f"{u.get('prompt_tokens',0):<10} {u.get('completion_tokens',0)}"
        )
    print("对比图:", out["chart"])


if __name__ == "__main__":
    main()
