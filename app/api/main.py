"""FastAPI 应用入口：lifespan 中构建带 checkpointer 的图。"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.agents.graph import build_graph
from app.api.routes import router
from app.config import get_settings
from app.logging_conf import setup_logging
from app.memory import checkpointer_context


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    async with checkpointer_context() as checkpointer:
        app.state.graph = build_graph(checkpointer=checkpointer)
        yield


app = FastAPI(title=get_settings().app_name, lifespan=lifespan)
app.include_router(router, prefix="/api")
