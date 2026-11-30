"""独立（HTTP）模式演示：调 8000 端口的原项目 app/api.py 跑一轮。

# 跑 demo 前必须起这个（8000，被测的 RAG 问答服务）
cd /Users/wangxu/Documents/本地私有化RAG知识库问答系统
conda run -n rag-kb uvicorn app.api:app --host 127.0.0.1 --port 8000

# 这个是评测平台 API（8002），只看历史结果/看板时才需要
cd /Users/wangxu/Documents/大模型自动化评测与可观测性平台
conda run -n rag-kb uvicorn app.main:app --host 127.0.0.1 --port 8002

"""
from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

os.environ.setdefault("JUDGE_MODEL", "qwen2.5:7b")
os.environ.setdefault("JUDGE_SAMPLES", "3")

from app import config
from app.dataset import load_dataset
from app.runner import run_evaluation


def main() -> None:
    items = load_dataset()
    print(f"接入方式 = HTTP（独立，访问 {config.RAG_BASE_URL}）")
    print(f"被测模型 = {config.CANDIDATE_MODEL}  评审模型 = {config.JUDGE_MODEL}  采样 = {config.JUDGE_SAMPLES} 次")
    print("=" * 70)
    summary = asyncio.run(
        run_evaluation(
            items,
            candidate_model=config.CANDIDATE_MODEL,
            judge_model=config.JUDGE_MODEL,
            samples=config.JUDGE_SAMPLES,
            version_name="http-demo",
        )
    )
    for r in summary["results"]:
        s = r["scores"]
        flag = " ★BadCase" if r["is_bad_case"] else ""
        print(f"[{r['item_id']}] {r['question']}")
        print(f"    答案: {r['answer'][:90]}")
        print(
            f"    准确率={s['accuracy']} 相关={s['relevance']} 事实={s['factuality']} 格式={s['format']} 安全={s['safety']}"
            f"  总分={r['weighted_total']}{flag}"
        )
    print("=" * 70)
    print("维度均值:", summary["means"])
    print("加权总分:", summary["weighted_total"])
    print("Bad Case 数:", summary["bad_case_count"])
    print("评审一致性(MAE):", {k: v["mae"] for k, v in summary["consistency"].items()})
    print("按模型用量:", summary["usage"])
    print("看板图片:", list(Path(config.OUTPUT_DIR).glob(f"*{summary['run_id']}*.png")))


if __name__ == "__main__":
    main()
