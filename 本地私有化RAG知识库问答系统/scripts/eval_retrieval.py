"""Top-K 与相似度阈值调优实验：观察不同参数下召回的片段与分数。

运行：
    conda run -n rag-kb python scripts/eval_retrieval.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import config  # noqa: E402
from app.rag import retrieve  # noqa: E402
from app.store import ingest_file  # noqa: E402

QUESTIONS = [
    "报销超过多少钱需要双重审批？",
    "员工一周最多可以远程办公几天？",
    "私有化部署对服务器配置有什么要求？",
]


def fmt(blocks):
    if not blocks:
        return "（无）"
    return " | ".join(f"{b['source']}({b['score']})" for b in blocks)


def main() -> None:
    for f in sorted(config.RAW_DIR.glob("*")):
        n = ingest_file(f)
        print(f"已入库 {f.name}: {n} 个切片")

    for q in QUESTIONS:
        print("=" * 60)
        print("Q:", q)
        for k in [3, 5, 8]:
            print(f"  top_k={k}: {fmt(retrieve(q, top_k=k))}")
        for th in [0.35, 0.45, 0.55]:
            print(f"  threshold={th}: {fmt(retrieve(q, top_k=8, threshold=th))}")


if __name__ == "__main__":
    main()
