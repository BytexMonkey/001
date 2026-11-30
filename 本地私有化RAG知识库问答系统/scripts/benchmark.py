"""模型横向对比：在 RAG 链路里跑同一批问题，测不同生成器的耗时与回答。

运行：
    conda run -n rag-kb python scripts/benchmark.py

说明：耗时受机器负载影响；回答质量请对照三条标准人工打分：
1) 是否答在点上并给出 [来源:]；2) 资料外问题是否正确拒答；3) 是否简洁。
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import config  # noqa: E402
from app.rag import ask  # noqa: E402
from app.store import ingest_file  # noqa: E402

MODELS = ["qwen2.5:7b", "qwen2.5:14b", "deepseek-r1:14b"]
QUESTIONS = [
    "请假需要提前几天申请？",
    "单笔报销超过多少元需要双重审批？",
    "私有化部署对服务器配置有什么要求？",
    "公司下午几点下班？",
]


def run_one(model: str, question: str):
    t0 = time.time()
    try:
        ans, blocks = ask(question, model=model)
        dt = time.time() - t0
        sources = ", ".join(b["source"] for b in blocks)
        return dt, ans, sources
    except Exception as exc:  # noqa: BLE001
        return time.time() - t0, f"ERROR: {exc}", ""


def main() -> None:
    for f in sorted(config.RAW_DIR.glob("*")):
        ingest_file(f)

    for model in MODELS:
        print("=" * 60)
        print(f"模型: {model}")
        times = []
        for q in QUESTIONS:
            dt, ans, sources = run_one(model, q)
            times.append(dt)
            print(f"  Q: {q}")
            print(f"    {dt:.1f}s → {ans.strip()[:120]}")
            print(f"    召回: {sources}")
        print(f"  平均耗时: {sum(times) / len(times):.1f}s")


if __name__ == "__main__":
    main()
