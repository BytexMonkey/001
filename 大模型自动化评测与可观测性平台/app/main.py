"""FastAPI 入口：暴露评测、版本对比、runs 查询与看板图接口。"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from . import config
from .promptstore import PromptStore
from .runner import run_evaluation

app = FastAPI(title="大模型自动化评测与可观测性平台", version="1.0.0")
store = PromptStore()


class EvalRequest(BaseModel):
    dataset: str | None = None
    candidate_model: str | None = None
    judge_model: str | None = None
    samples: int | None = None
    version_name: str | None = None


class PromptRegisterRequest(BaseModel):
    name: str
    template: str
    params: dict | None = None


class CompareRequest(BaseModel):
    configs: list[dict]
    dataset: str | None = None
    judge_model: str | None = None
    samples: int | None = None


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "mode": "http", "rag_url": config.RAG_BASE_URL}


@app.get("/")
def index() -> dict:
    return {
        "status": "ok",
        "endpoints": [
            "GET /health",
            "GET /runs",
            "GET /runs/{run_id}",
            "GET /runs/{run_id}/calls",
            "GET /dashboard/{run_id}/badcase.png",
            "GET /dashboard/{run_id}/trend.png",
            "POST /eval/run",
            "POST /eval/compare",
            "POST /prompts",
            "GET /compare/{name}?v1=&v2=",
        ],
    }


@app.post("/eval/run")
async def run(req: EvalRequest) -> dict:
    return await run_evaluation(
        dataset=req.dataset,
        candidate_model=req.candidate_model,
        judge_model=req.judge_model,
        samples=req.samples,
        version_name=req.version_name,
    )


@app.post("/eval/compare")
async def compare_models(req: CompareRequest) -> dict:
    from .compare import run_comparison

    return await run_comparison(
        req.configs,
        dataset=req.dataset,
        judge_model=req.judge_model,
        samples=req.samples,
    )


@app.post("/prompts")
def register_prompt(req: PromptRegisterRequest) -> dict:
    return store.register(req.name, req.template, req.params)


@app.get("/prompts/{name}")
def get_prompt(name: str, version: str | None = None) -> dict:
    v = store.get(name, version)
    if not v:
        return {"error": "版本不存在"}
    return v


@app.get("/compare/{name}")
def compare(name: str, v1: str, v2: str) -> dict:
    return store.compare(name, v1, v2)


@app.get("/runs")
def list_runs() -> list[dict]:
    from .storage import EvalRun, get_session

    session = get_session()
    try:
        rows = (
            session.query(EvalRun)
            .order_by(EvalRun.created_at.desc())
            .limit(50)
            .all()
        )
        return [
            {
                "run_id": r.run_id,
                "version_name": r.version_name,
                "candidate_model": r.candidate_model,
                "judge_model": r.judge_model,
                "samples": r.samples,
                "weighted_total": r.weighted_total,
                "created_at": str(r.created_at),
            }
            for r in rows
        ]
    finally:
        session.close()


@app.get("/runs/{run_id}")
def run_detail(run_id: str) -> dict:
    from .storage import EvalResult, EvalRun, get_session

    session = get_session()
    try:
        run = session.get(EvalRun, run_id)
        if not run:
            raise HTTPException(status_code=404, detail="run 不存在")
        results = (
            session.query(EvalResult)
            .filter(EvalResult.run_id == run_id)
            .all()
        )
        bad_cases = [
            {"item_id": r.item_id, "category": r.category, "question": r.question, "scores": r.scores}
            for r in results
            if r.is_bad_case
        ]
        return {
            "run_id": run.run_id,
            "version_name": run.version_name,
            "candidate_model": run.candidate_model,
            "judge_model": run.judge_model,
            "weighted_total": run.weighted_total,
            "created_at": str(run.created_at),
            "bad_case_count": len(bad_cases),
            "bad_cases": bad_cases,
            "results": [
                {
                    "item_id": r.item_id,
                    "category": r.category,
                    "question": r.question,
                    "answer": r.answer,
                    "scores": r.scores,
                    "is_bad_case": bool(r.is_bad_case),
                }
                for r in results
            ],
        }
    finally:
        session.close()


@app.get("/runs/{run_id}/calls")
def run_calls(run_id: str) -> list[dict]:
    """该轮全部模型调用的调用链：trace_id 关联同一评测条目的 RAG 与评审调用。"""
    from .storage import LLMCall, get_session

    session = get_session()
    try:
        rows = session.query(LLMCall).filter(LLMCall.run_id == run_id).all()
        return [
            {
                "trace_id": r.trace_id,
                "model": r.model,
                "scenario": r.scenario,
                "status": r.status,
                "error": r.error,
                "input_text": (r.input_text or "")[:500],
                "output_text": (r.output_text or "")[:500],
                "first_token_ms": r.first_token_ms,
                "total_ms": r.total_ms,
                "prompt_tokens": r.prompt_tokens,
                "completion_tokens": r.completion_tokens,
            }
            for r in rows
        ]
    finally:
        session.close()


@app.get("/dashboard/{run_id}/badcase.png")
def dashboard_badcase(run_id: str):
    path = config.OUTPUT_DIR / f"badcase_{run_id}.png"
    if not path.exists():
        raise HTTPException(status_code=404, detail="看板图不存在，请先跑一轮评测")
    return FileResponse(path, media_type="image/png")


@app.get("/dashboard/{run_id}/trend.png")
def dashboard_trend(run_id: str):
    path = config.OUTPUT_DIR / f"trend_{run_id}.png"
    if not path.exists():
        raise HTTPException(status_code=404, detail="看板图不存在，请先跑一轮评测")
    return FileResponse(path, media_type="image/png")
