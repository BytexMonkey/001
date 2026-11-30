"""评测命令行入口：跑一轮评测，支持 Prompt 版本注册、落库与回归判断。"""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import config
from app.promptstore import PromptStore
from app.regression import check_regression
from app.runner import run_evaluation


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default=None)
    ap.add_argument("--candidate", default=config.CANDIDATE_MODEL)
    ap.add_argument("--judge", default=config.JUDGE_MODEL)
    ap.add_argument("--samples", type=int, default=config.JUDGE_SAMPLES)
    ap.add_argument("--version", default=None, help="运行标签（如 v1）")
    ap.add_argument("--prompt-name", default="rag_system_prompt")
    ap.add_argument("--prompt-template", default=None, help="Prompt 模板文件，注册新版本")
    ap.add_argument("--baseline", default=None, help="基线版本号，用于回归判断")
    ap.add_argument("--no-persist", action="store_true")
    args = ap.parse_args()

    store = PromptStore()
    system_prompt = None
    version_label = None
    if args.prompt_template:
        system_prompt = Path(args.prompt_template).read_text(encoding="utf-8")
        params = {
            "candidate_model": args.candidate,
            "judge_model": args.judge,
            "samples": args.samples,
        }
        info = store.register(args.prompt_name, system_prompt, params)
        version_label = info["version"]

    version_name = (
        f"{args.prompt_name}@{version_label}" if version_label else args.version
    )
    summary = asyncio.run(
        run_evaluation(
            dataset=args.dataset,
            candidate_model=args.candidate,
            judge_model=args.judge,
            samples=args.samples,
            system_prompt=system_prompt,
            version_name=version_name,
            persist=not args.no_persist,
        )
    )

    print("=" * 60)
    print(f"run_id={summary['run_id']}  items={summary['n_items']}  耗时={summary['elapsed_s']}s")
    print("维度均值:", summary["means"])
    print("加权总分:", summary["weighted_total"])
    print("Bad Case 数:", summary["bad_case_count"])
    print("评审一致性:", summary["consistency"])
    print("按模型用量:", summary["usage"])

    if version_label:
        metrics = {
            **summary["means"],
            "weighted_total": summary["weighted_total"],
            "bad_case_count": summary["bad_case_count"],
        }
        store.update_metrics(args.prompt_name, version_label, metrics)
        if args.baseline:
            base = store.get(args.prompt_name, args.baseline)
            if base and base.get("metrics"):
                reg = check_regression(base["metrics"], metrics)
                print("回归判断:", reg)
                if not reg["passed"]:
                    print("⚠️  关键指标低于基线阈值，触发警告！")
            else:
                print(f"未找到基线版本 {args.baseline}，跳过回归判断")


if __name__ == "__main__":
    main()
