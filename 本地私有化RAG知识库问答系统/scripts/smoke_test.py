"""
端到端冒烟测试：验证模型、向量化、入库、检索、生成全链路。

运行（conda 环境）：
    conda run -n rag-kb python scripts/smoke_test.py
"""
import sys
from pathlib import Path

# 让脚本在任意目录运行时都能导入项目根目录下的 app 包
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def main() -> None:
    print(f"python = {sys.version.split()[0]}")

    # 1. 依赖可用性
    import chromadb  # noqa: F401
    import langchain  # noqa: F401
    import langchain_chroma  # noqa: F401
    import langchain_ollama  # noqa: F401
    import streamlit  # noqa: F401
    import pypdf  # noqa: F401
    import docx  # noqa: F401
    import charset_normalizer  # noqa: F401
    print("依赖导入正常")

    # 2. 模型冒烟
    from langchain_ollama import ChatOllama, OllamaEmbeddings
    emb = OllamaEmbeddings(model="bge-m3")
    dim = len(emb.embed_query("中文向量化测试"))
    print(f"向量模型 bge-m3 维度 = {dim}")
    llm = ChatOllama(model="qwen2.5:7b", temperature=0.1)
    print("生成模型回答:", llm.invoke("用一句话介绍你自己").content)

    # 3. 入库 + 问答
    from app.rag import ask
    from app.store import ingest_file
    from app import config
    n = ingest_file(config.RAW_DIR / "员工手册示例.txt")
    print(f"切片数 = {n}")

    questions = [
        "请假需要提前几天申请？",
        "年假最多多少天？",
        "公司下午几点下班？",
        "单笔报销超过多少需要双重审批？",
    ]
    for q in questions:
        ans, blocks = ask(q)
        print("-" * 40)
        print("Q:", q)
        print("A:", ans)
        print("来源:", [(b["source"], b["score"]) for b in blocks])


if __name__ == "__main__":
    main()
