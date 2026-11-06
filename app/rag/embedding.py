"""向量化：本机 Ollama bge-m3。"""

from functools import lru_cache

from langchain_ollama import OllamaEmbeddings

from app.config import get_settings


@lru_cache
def get_embeddings() -> OllamaEmbeddings:
    settings = get_settings()
    return OllamaEmbeddings(
        model=settings.embedding_model,
        base_url=settings.ollama_base_url,
    )
