"""指标落库：SQLAlchemy + MySQL（可降级 SQLite）。"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy import inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

from . import config

Base = declarative_base()


class EvalRun(Base):
    __tablename__ = "eval_runs"
    run_id = Column(String(64), primary_key=True)
    dataset_name = Column(String(255))
    version_name = Column(String(64), nullable=True)
    candidate_model = Column(String(64))
    judge_model = Column(String(64))
    samples = Column(Integer)
    weighted_total = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.now)


class EvalResult(Base):
    __tablename__ = "eval_results"
    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(64), index=True)
    item_id = Column(String(64))
    category = Column(String(64), nullable=True)
    question = Column(Text)
    answer = Column(Text)
    scores = Column(JSON)
    is_bad_case = Column(Integer, default=0)
    error = Column(Text, nullable=True)
    trace_id = Column(String(64), nullable=True)
    total_ms = Column(Float, nullable=True)
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)


class LLMCall(Base):
    __tablename__ = "llm_calls"
    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(64), index=True)
    model = Column(String(64))
    scenario = Column(String(32))
    trace_id = Column(String(64), index=True, nullable=True)
    input_text = Column(Text, nullable=True)
    output_text = Column(Text, nullable=True)
    error = Column(Text, nullable=True)
    status = Column(String(16), default="ok")
    first_token_ms = Column(Float, nullable=True)
    total_ms = Column(Float, nullable=True)
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)


class VersionMetric(Base):
    __tablename__ = "version_metrics"
    id = Column(Integer, primary_key=True, autoincrement=True)
    run_id = Column(String(64), index=True)
    version_name = Column(String(64))
    dimension = Column(String(32))
    value = Column(Float)


_engine = None
_Session = None


def init_db(url: str | None = None) -> None:
    global _engine, _Session
    _engine = create_engine(url or config.DATABASE_URL, pool_pre_ping=True, future=True)
    Base.metadata.create_all(_engine)
    _migrate(_engine)
    _Session = sessionmaker(bind=_engine, expire_on_commit=False)


def _migrate(engine) -> None:
    """给已存在的旧表补齐新增列（create_all 不会 ALTER 已有表）。"""
    additions = {
        "eval_results": {"error": "TEXT", "trace_id": "VARCHAR(64)"},
        "llm_calls": {
            "trace_id": "VARCHAR(64)",
            "input_text": "TEXT",
            "output_text": "TEXT",
            "error": "TEXT",
            "status": "VARCHAR(16)",
        },
    }
    insp = inspect(engine)
    with engine.begin() as conn:
        for table, cols in additions.items():
            if table not in insp.get_table_names():
                continue
            existing = {c["name"] for c in insp.get_columns(table)}
            for name, ddl in cols.items():
                if name not in existing:
                    conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {ddl}"))


def get_session():
    global _Session
    if _Session is None:
        init_db()
    return _Session()
