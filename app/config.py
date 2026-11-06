"""应用配置：pydantic-settings 统一管理，启动时 fail-fast 校验必填项。"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # 应用
    app_name: str = "知物智能客服多 Agent 系统"
    secret_key: str
    access_token_expire_minutes: int = 8 * 60

    # 模型：Ollama 本机推理（Metal 加速），不容器化
    ollama_base_url: str = "http://localhost:11434"
    llm_model: str = "qwen2.5:7b"
    embedding_model: str = "bge-m3"
    llm_temperature: float = 0.2
    llm_timeout: float = 120.0

    # RAG
    chroma_dir: str = str(PROJECT_ROOT / "data" / "chroma")
    kb_dir: str = str(PROJECT_ROOT / "data" / "kb")
    rag_top_k: int = 4
    rag_similarity_threshold: float = 0.55
    chunk_size: int = 800
    chunk_overlap: int = 120

    # MySQL
    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_user: str = "root"
    mysql_password: str = ""
    mysql_db: str = "zhishi_cs"
    mysql_url: str | None = None

    # 短期记忆（LangGraph checkpointer）
    checkpoint_dir: str = str(PROJECT_ROOT / "data" / "checkpoints")

    @property
    def database_url(self) -> str:
        if self.mysql_url:
            return self.mysql_url
        return (
            f"mysql+pymysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_db}?charset=utf8mb4"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
