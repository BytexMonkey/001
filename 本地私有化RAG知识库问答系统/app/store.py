"""向量化与本地向量库：bge-m3 嵌入 + Chroma 持久化。

面试要点：
- Chroma 是本地持久化的向量库，数据落在 data/chroma；
- 增量导入：同一文档重新导入时先删掉旧切片，避免重复；
- 每个切片带 source/page 元数据，便于检索结果溯源。
"""
from __future__ import annotations

import threading
from pathlib import Path

from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings

from . import config
from .loaders import load_document
from .chunker import chunk_blocks

_vectorstore: Chroma | None = None
_vectorstore_lock = threading.Lock()


def get_embeddings() -> OllamaEmbeddings:
    return OllamaEmbeddings(model=config.EMBED_MODEL, **config.ollama_kwargs())


def get_vectorstore() -> Chroma:
    """返回单例向量库（线程安全），并发请求下避免重复创建 Chroma 客户端引发竞态。"""
    global _vectorstore
    if _vectorstore is not None:
        return _vectorstore
    with _vectorstore_lock:
        if _vectorstore is None:
            config.CHROMA_DIR.mkdir(parents=True, exist_ok=True)
            _vectorstore = Chroma(
                persist_directory=str(config.CHROMA_DIR),
                embedding_function=get_embeddings(),
            )
        return _vectorstore


def ingest_file(path: str | Path) -> int:
    """把一个文档切成块、向量化并写入 Chroma。返回写入的切片数。"""
    path = Path(path)
    blocks = load_document(path)
    chunks = chunk_blocks(blocks)
    if not chunks:
        return 0

    source = path.name
    texts = [c["text"] for c in chunks]
    metadatas = []
    for c in chunks:
        meta = {"source": c["source"]}
        if c.get("page") is not None:
            meta["page"] = c["page"]
        metadatas.append(meta)
    ids = [f"{source}#{i}" for i in range(len(chunks))]

    vs = get_vectorstore()
    # 增量导入：先清掉该文档的旧切片，再写入新的，避免重复
    try:
        vs.delete(where={"source": source})
    except Exception:
        pass
    vs.add_texts(texts, metadatas=metadatas, ids=ids)
    return len(chunks)


def clear_store() -> None:
    """清空向量库（谨慎使用）。"""
    global _vectorstore
    vs = get_vectorstore()
    try:
        vs.delete_collection()
    except Exception:
        pass
    _vectorstore = None
