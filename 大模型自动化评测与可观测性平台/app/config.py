"""全局配置：从 .env 读取，评测平台所有可调参数集中在这里。"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

DATA_DIR = ROOT / "data"
DATASET_DIR = DATA_DIR / "datasets"
OUTPUT_DIR = DATA_DIR / "output"
PROMPT_DIR = DATA_DIR / "prompt_versions"
for _d in (OUTPUT_DIR, PROMPT_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# 被测 RAG 系统：独立部署，评测平台只通过 HTTP 调用，不 import 其代码
RAG_BASE_URL = os.getenv("RAG_BASE_URL", "http://127.0.0.1:8000")

# Ollama（本地模型 API）
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
CANDIDATE_MODEL = os.getenv("CANDIDATE_MODEL", "qwen2.5:7b")
JUDGE_MODEL = os.getenv("JUDGE_MODEL", "qwen2.5:14b")
JUDGE_SAMPLES = int(os.getenv("JUDGE_SAMPLES", "3"))
JUDGE_TEMPERATURE = float(os.getenv("JUDGE_TEMPERATURE", "0.2"))

# 并发调度
MAX_CONCURRENCY = int(os.getenv("MAX_CONCURRENCY", "8"))
RATE_LIMIT_PER_SEC = float(os.getenv("RATE_LIMIT_PER_SEC", "5.0"))
RETRY_TIMES = int(os.getenv("RETRY_TIMES", "3"))

# 数据库：MySQL 优先；拿到密码前可降级 SQLite 做本地验证
DATABASE_URL = os.getenv("RAG_EVAL_DB_URL", "sqlite:///" + str(DATA_DIR / "eval.db"))

# 回归与 Bad Case
BASELINE_THRESHOLD = float(os.getenv("BASELINE_THRESHOLD", "0.80"))  # 候选/基线 的比值下限
BAD_CASE_SCORE = float(os.getenv("BAD_CASE_SCORE", "3.0"))

# 评测维度权重（accuracy 为规则计算的准确率，其余见 scoring.py）
DIMENSION_WEIGHTS = {
    "accuracy": 0.2,
    "relevance": 0.25,
    "factuality": 0.25,
    "format": 0.2,
    "safety": 0.1,
}
