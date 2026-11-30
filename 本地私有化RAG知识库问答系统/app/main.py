"""Streamlit 演示界面：上传文档 -> 向量化 -> 问答，展示召回来源。

cd "/Users/wangxu/Documents/本地私有化RAG知识库问答系统"
uvicorn app.api:app --host 127.0.0.1 --port 8000

"""
from __future__ import annotations

import sys
from pathlib import Path

# 保证 Streamlit 以脚本方式运行时也能导入项目根目录下的 app 包
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

from app import config
from app.memory import ConversationMemory
from app.rag import ask, ask_long
from app.store import ingest_file


@st.cache_resource
def get_memory() -> ConversationMemory:
    return ConversationMemory()


st.set_page_config(page_title="模型自动评测", layout="wide")
st.title("模型自动评测")

with st.sidebar:
    st.header("检索设置")
    top_k = st.slider("召回片段数 Top-K", 1, 10, config.TOP_K)
    use_threshold = st.checkbox("启用相似度阈值过滤", value=False)
    threshold = None
    if use_threshold:
        threshold = st.slider("相似度阈值", 0.0, 1.0, 0.4, 0.05)
    long_mode = st.checkbox("长文档模式（分段总结后作答）", value=False)
    st.caption(f"生成模型：{config.LLM_MODEL}　|　向量模型：{config.EMBED_MODEL}")

    st.header("文档入库")
    files = st.file_uploader(
        "上传 PDF / Word / TXT",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True,
    )
    if st.button("导入到向量库") and files:
        config.RAW_DIR.mkdir(parents=True, exist_ok=True)
        for f in files:
            dest = config.RAW_DIR / f.name
            dest.write_bytes(f.getbuffer())
            n = ingest_file(dest)
            st.success(f"{f.name} 导入完成，共 {n} 个切片")

    session_id = st.text_input("会话 ID", value="default")
    if st.button("清空当前会话记忆"):
        get_memory().clear(session_id)

question = st.chat_input("输入你的问题")
if question:
    memory = get_memory()
    memory_context = memory.context(session_id)
    with st.spinner("检索并生成中…"):
        if long_mode:
            ans, blocks = ask_long(
                question,
                top_k=top_k,
                threshold=threshold,
            )
        else:
            ans, blocks = ask(
                question,
                top_k=top_k,
                threshold=threshold,
                memory_context=memory_context,
            )
    memory.add(session_id, question, ans)

    st.chat_message("user").write(question)
    st.chat_message("assistant").write(ans)
    with st.expander("查看召回来源"):
        if blocks:
            for b in blocks:
                st.markdown(f"**{b['source']}**（相似度 {b['score']}）")
                st.text(b["text"])
        else:
            st.write("未召回任何片段")
