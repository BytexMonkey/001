"""
FastAPI 接口：把 RAG 问答封装成 HTTP 服务，供容器化部署。

启动：
    uvicorn app.api:app --host 0.0.0.0 --port 8000
"""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

from app.memory import ConversationMemory
from app.rag import ask, ask_long
from app.store import ingest_file

app = FastAPI(title="模型自动评测")
memory = ConversationMemory()


@app.get("/", include_in_schema=False)
def index():
    """根路径：跳到交互式接口文档，方便浏览器直接访问。"""
    return RedirectResponse(url="/docs")


class AskRequest(BaseModel):
    question: str
    top_k: int = 5
    threshold: float | None = None
    session_id: str = "default"
    long_mode: bool = False


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/ask")
def ask_api(req: AskRequest) -> dict:
    mem = memory.context(req.session_id)
    if req.long_mode:
        ans, blocks = ask_long(req.question, top_k=req.top_k, threshold=req.threshold)
    else:
        ans, blocks = ask(
            req.question,
            top_k=req.top_k,
            threshold=req.threshold,
            memory_context=mem,
        )
    memory.add(req.session_id, req.question, ans)
    return {
        "answer": ans,
        "sources": [
            {
                "source": b["source"],
                "page": b.get("page"),
                "score": b.get("score"),
                "text": b["text"],
            }
            for b in blocks
        ],
    }


@app.post("/ingest")
def ingest_api(path: str) -> dict:
    n = ingest_file(path)
    return {"chunks": n}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.api:app", host="127.0.0.1", port=8000, reload=True)
