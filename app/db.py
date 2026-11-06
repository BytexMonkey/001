"""MySQL 连接与会话管理（SQLAlchemy 2.x）。"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

from app.config import get_settings


Base = declarative_base()

_engine = None
_session_factory = None


def _get_engine():
    global _engine, _session_factory
    if _engine is None:
        settings = get_settings()
        _engine = create_engine(
            settings.database_url,
            pool_pre_ping=True,
            pool_recycle=3600,
            echo=False,
        )
        _session_factory = sessionmaker(
            bind=_engine, autocommit=False, autoflush=False
        )
    return _engine


def get_session_factory() -> sessionmaker:
    _get_engine()
    return _session_factory


def get_engine():
    return _get_engine()


def get_db() -> Generator[Session, None, None]:
    db = get_session_factory()()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """建表。models 在函数内导入，避免循环依赖。"""
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=_get_engine())
