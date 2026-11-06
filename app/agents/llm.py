"""模型工厂：DeepSeek / Qwen 通过 Ollama 的 OpenAI 兼容接口一键切换。"""

from functools import lru_cache

from langchain_openai import ChatOpenAI

from app.config import get_settings


@lru_cache
def get_llm(model: str | None = None) -> ChatOpenAI:
    settings = get_settings()
    return ChatOpenAI(
        model=model or settings.llm_model,
        base_url=f"{settings.ollama_base_url}/v1",
        api_key="ollama",
        temperature=settings.llm_temperature,
        timeout=settings.llm_timeout,
    )
