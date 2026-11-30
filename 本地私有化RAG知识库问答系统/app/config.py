"""全局配置：模型、切片、召回参数集中在这里，方便对比。"""
import os
from pathlib import Path

# 根目录
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
CHROMA_DIR = DATA_DIR / "chroma"

# 模型（Metal 原生加速，不容器化推理层）
LLM_MODEL = "qwen2.5:7b"
EMBED_MODEL = "bge-m3"

# 容器化时，Ollama 跑在宿主机，容器内通过 host.docker.internal 访问；
# 本机直接运行时保持 None，走默认的 localhost:11434。
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL") or None


def ollama_kwargs() -> dict:
    """返回给 ChatOllama / OllamaEmbeddings 的连接参数。"""
    return {"base_url": OLLAMA_BASE_URL} if OLLAMA_BASE_URL else {}

# 生成参数
TEMPERATURE = 0.1          # 问答场景取低值，降低随机性、减少编造
MAX_TOKENS = 1024

# 切片策略：语义段落优先，字符长度兜底
CHUNK_SIZE = 500           # 每个切片的字符数上限（兜底阈值）
CHUNK_OVERLAP = 60         # 相邻切片重叠字符数，防止边界信息被切断

# 检索召回参数（Top-K 与阈值的取舍）
TOP_K = 5                  # 召回片段数
SCORE_THRESHOLD = None     # 相似度阈值；None 表示不过滤，对比实验时再开

# 多轮对话记忆
MEMORY_TURNS = 6           # 注入上下文的近期轮数
MEMORY_ANSWER_CAP = 200    # 历史回答截断长度，避免冗长原文挤占上下文
