"""Chroma 向量库：入库、检索、相似度阈值拒答。"""

from pathlib import Path

import chromadb

from app.config import get_settings
from app.rag.chunker import split_text
from app.rag.embedding import get_embeddings


_client = None


def _get_client() -> chromadb.ClientAPI:
    global _client
    if _client is None:
        settings = get_settings()
        Path(settings.chroma_dir).mkdir(parents=True, exist_ok=True)
        _client = chromadb.PersistentClient(path=settings.chroma_dir)
    return _client


def get_collection(name: str = "product_kb"):
    return _get_client().get_or_create_collection(
        name=name, metadata={"hnsw:space": "cosine"}
    )


def index_text(text: str, source: str, doc_id: str | None = None) -> int:
    settings = get_settings()
    chunks = split_text(text, settings.chunk_size, settings.chunk_overlap)
    if not chunks:
        return 0
    doc_id = doc_id or f"{source}-{hash(text) & 0xFFFFFFFF:08x}"
    embeddings = get_embeddings()
    vectors = [embeddings.embed_query(c) for c in chunks]
    collection = get_collection()
    collection.add(
        ids=[f"{doc_id}-{i}" for i in range(len(chunks))],
        documents=chunks,
        metadatas=[{"source": source} for _ in chunks],
        embeddings=vectors,
    )
    return len(chunks)


def search(
    query: str,
    top_k: int | None = None,
    threshold: float | None = None,
) -> list[dict]:
    """检索并返回高于相似度阈值的结果；低于阈值即视为「知识库外」拒答。"""
    settings = get_settings()
    top_k = top_k or settings.rag_top_k
    threshold = settings.rag_similarity_threshold if threshold is None else threshold

    collection = get_collection()
    if collection.count() == 0:
        return []

    query_embedding = get_embeddings().embed_query(query)
    result = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        include=["documents", "metadatas", "distances"],
    )

    hits: list[dict] = []
    documents = result.get("documents") or [[]]
    metadatas = result.get("metadatas") or [[]]
    distances = result.get("distances") or [[]]
    for doc, meta, dist in zip(documents[0], metadatas[0], distances[0]):
        # chroma 的 cosine 空间返回的是余弦距离，相似度 = 1 - 距离
        score = 1 - dist
        if score >= threshold:
            hits.append(
                {
                    "text": doc,
                    "source": (meta or {}).get("source", ""),
                    "score": round(score, 4),
                }
            )
    hits.sort(key=lambda h: h["score"], reverse=True)
    return hits
