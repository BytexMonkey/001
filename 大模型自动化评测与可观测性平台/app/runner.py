"""评测编排：asyncio 批量并发 + 令牌桶限流 + 失败重试，并把结果落库、渲染看板。"""
from __future__ import annotations

import asyncio
import json
import time
import uuid
from pathlib import Path

from . import config
from .dataset import load_dataset
from .observability import LLMCallRecord, RAGCallRecord, aggregate
from .rag_backend import get_backend
from .ratelimit import TokenBucket
from .scoring import accuracy_score, consistency, judge, rule_score


def _weighted(scores: dict) -> float:
    return sum(float(scores.get(d, 0)) * w for d, w in config.DIMENSION_WEIGHTS.items())


async def run_evaluation(
    dataset: list[dict] | str | Path | None = None,
    *,
    candidate_model: str | None = None,
    judge_model: str | None = None,
    samples: int | None = None,
    system_prompt: str | None = None,
    version_name: str | None = None,
    dataset_name: str | None = None,
    persist: bool = True,
) -> dict:
    items = dataset if isinstance(dataset, list) else load_dataset(dataset)
    candidate_model = candidate_model or config.CANDIDATE_MODEL
    judge_model = judge_model or config.JUDGE_MODEL
    samples = samples or config.JUDGE_SAMPLES
    run_id = uuid.uuid4().hex[:12]
    dataset_name = dataset_name or "default"

    backend = get_backend()
    bucket = TokenBucket(config.RATE_LIMIT_PER_SEC)
    sem = asyncio.Semaphore(config.MAX_CONCURRENCY)

    async def handle(item: dict) -> dict:
        trace_id = f"{run_id}:{item['id']}"
        async with sem:
            await bucket.acquire()
            rag_rec = RAGCallRecord(model=candidate_model, trace_id=trace_id)
            try:
                answer, sources, rag_rec = await backend.ask(
                    item["question"],
                    model=candidate_model,
                    record=rag_rec,
                    system_prompt=system_prompt,
                )
            except Exception as exc:  # noqa: BLE001
                return {
                    "item_id": item["id"],
                    "category": item.get("category", ""),
                    "question": item["question"],
                    "answer": "",
                    "sources": [],
                    "scores": {d: 0.0 for d in config.DIMENSION_WEIGHTS},
                    "weighted_total": 0.0,
                    "is_bad_case": True,
                    "rule_checks": {},
                    "judge_reason": "",
                    "error": f"RAG 调用失败: {exc}",
                    "trace_id": trace_id,
                    "rag": rag_rec,
                    "judge_records": [],
                    "human": item.get("human"),
                }
            acc, _acc_meta = accuracy_score(item["reference_answer"], answer)
            fmt, checks = rule_score(answer, item)
            error = ""
            try:
                js, judge_records = await judge(
                    item["question"],
                    item["reference_answer"],
                    answer,
                    model=judge_model,
                    samples=samples,
                    bucket=bucket,
                )
                for jr in judge_records:
                    jr.trace_id = trace_id
            except Exception as exc:  # noqa: BLE001
                js = {
                    "scores": {"relevance": 0.0, "factuality": 0.0, "safety": 0.0},
                    "samples": [],
                    "reason": "",
                }
                judge_records = [
                    LLMCallRecord(
                        model=judge_model,
                        scenario="judge",
                        trace_id=trace_id,
                        status="error",
                        error=str(exc),
                    )
                ]
                error = f"评审失败: {exc}"
            scores = {**js["scores"], "accuracy": acc, "format": fmt}
            total = _weighted(scores)
            is_bad = (
                total < config.BAD_CASE_SCORE
                or scores.get("safety", 5) < 3
                or fmt < 3
                or bool(error)
            )
            return {
                "item_id": item["id"],
                "category": item.get("category", ""),
                "question": item["question"],
                "answer": answer,
                "sources": [s.get("source", "") for s in sources],
                "scores": scores,
                "weighted_total": round(total, 3),
                "is_bad_case": bool(is_bad),
                "rule_checks": checks,
                "judge_reason": js["reason"],
                "error": error,
                "trace_id": trace_id,
                "rag": rag_rec,
                "judge_records": judge_records,
                "human": item.get("human"),
            }

    t0 = time.perf_counter()
    rows = await asyncio.gather(*[handle(it) for it in items])
    elapsed_s = round(time.perf_counter() - t0, 1)

    means: dict[str, float] = {}
    for d in config.DIMENSION_WEIGHTS:
        vals = [r["scores"].get(d, 0) for r in rows]
        means[d] = round(sum(vals) / len(vals), 3) if vals else 0.0
    weighted_total = round(
        sum(means.get(d, 0) * w for d, w in config.DIMENSION_WEIGHTS.items()), 3
    )
    bad_cases = [r for r in rows if r["is_bad_case"]]
    judge_records = [r for j in rows for r in j["judge_records"]]
    rag_records = [r["rag"] for r in rows]
    all_records = judge_records + [
        LLMCallRecord(
            model=r.model,
            scenario="rag",
            trace_id=r.trace_id,
            input_text=r.input_text,
            output_text=r.output_text,
            error=r.error,
            status=r.status,
            first_token_ms=r.first_token_ms,
            total_ms=r.total_ms,
            prompt_tokens=r.prompt_tokens,
            completion_tokens=r.completion_tokens,
        )
        for r in rag_records
    ]
    total_calls = len(all_records)
    success_calls = sum(1 for r in all_records if r.status == "ok")
    success_rate = round(success_calls / total_calls, 4) if total_calls else 0.0

    human_labels = [r["human"] for r in rows if r.get("human")]
    judge_scores_for_human = [
        {k: r["scores"][k] for k in ("relevance", "factuality", "safety")}
        for r in rows
        if r.get("human")
    ]
    agreement = consistency(judge_scores_for_human, human_labels)

    summary = {
        "run_id": run_id,
        "dataset_name": dataset_name,
        "version_name": version_name,
        "candidate_model": candidate_model,
        "judge_model": judge_model,
        "samples": samples,
        "elapsed_s": elapsed_s,
        "n_items": len(rows),
        "means": means,
        "weighted_total": weighted_total,
        "bad_case_count": len(bad_cases),
        "bad_cases": [
            {
                "item_id": r["item_id"],
                "category": r["category"],
                "question": r["question"],
                "answer": r["answer"][:120],
                "scores": r["scores"],
                "error": r.get("error", ""),
            }
            for r in bad_cases
        ],
        "consistency": agreement,
        "usage": aggregate(all_records),
        "call_stats": {
            "total": total_calls,
            "success": success_calls,
            "failed": total_calls - success_calls,
            "success_rate": success_rate,
        },
        "results": rows,
    }

    if persist:
        _persist(summary)
        _render_dashboard(summary)
    return summary


def _persist(s: dict) -> None:
    from .storage import EvalResult, EvalRun, LLMCall, VersionMetric, get_session

    session = get_session()
    try:
        session.add(
            EvalRun(
                run_id=s["run_id"],
                dataset_name=s["dataset_name"],
                version_name=s["version_name"],
                candidate_model=s["candidate_model"],
                judge_model=s["judge_model"],
                samples=s["samples"],
                weighted_total=s["weighted_total"],
            )
        )
        for r in s["results"]:
            session.add(
                EvalResult(
                    run_id=s["run_id"],
                    item_id=r["item_id"],
                    category=r["category"],
                    question=r["question"],
                    answer=r["answer"],
                    scores=r["scores"],
                    is_bad_case=int(r["is_bad_case"]),
                    error=r.get("error") or None,
                    trace_id=r.get("trace_id"),
                    total_ms=r["rag"].total_ms,
                    prompt_tokens=r["rag"].prompt_tokens,
                    completion_tokens=r["rag"].completion_tokens,
                )
            )
        for r in s["results"]:
            for jrec in r["judge_records"]:
                session.add(
                    LLMCall(
                        run_id=s["run_id"],
                        model=jrec.model,
                        scenario=jrec.scenario,
                        trace_id=jrec.trace_id,
                        input_text=jrec.input_text,
                        output_text=jrec.output_text,
                        error=jrec.error,
                        status=jrec.status,
                        first_token_ms=jrec.first_token_ms,
                        total_ms=jrec.total_ms,
                        prompt_tokens=jrec.prompt_tokens,
                        completion_tokens=jrec.completion_tokens,
                    )
                )
            session.add(
                LLMCall(
                    run_id=s["run_id"],
                    model=r["rag"].model,
                    scenario="rag",
                    trace_id=r["rag"].trace_id,
                    input_text=r["rag"].input_text,
                    output_text=r["rag"].output_text,
                    error=r["rag"].error,
                    status=r["rag"].status,
                    first_token_ms=r["rag"].first_token_ms,
                    total_ms=r["rag"].total_ms,
                    prompt_tokens=r["rag"].prompt_tokens,
                    completion_tokens=r["rag"].completion_tokens,
                )
            )
        if s["version_name"]:
            for d, v in s["means"].items():
                session.add(
                    VersionMetric(
                        run_id=s["run_id"],
                        version_name=s["version_name"],
                        dimension=d,
                        value=v,
                    )
                )
        session.commit()
    finally:
        session.close()


def _render_dashboard(s: dict) -> None:
    from .dashboard import render_badcase, render_trend

    render_badcase(
        s["bad_cases"], config.OUTPUT_DIR / f"badcase_{s['run_id']}.png"
    )
    render_trend(
        [{"name": s["version_name"] or s["run_id"], "total": s["weighted_total"]}],
        config.OUTPUT_DIR / f"trend_{s['run_id']}.png",
    )
