"""调用观测：记录每次模型调用的 Token、首字延迟、总耗时，并按模型聚合。"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class LLMCallRecord:
    model: str = ""
    scenario: str = "judge"
    trace_id: str = ""
    input_text: str = ""
    output_text: str = ""
    error: str = ""
    status: str = "ok"
    first_token_ms: float | None = None
    total_ms: float | None = None
    prompt_tokens: int = 0
    completion_tokens: int = 0


@dataclass
class RAGCallRecord:
    model: str = ""
    trace_id: str = ""
    input_text: str = ""
    output_text: str = ""
    error: str = ""
    status: str = "ok"
    first_token_ms: float | None = None
    total_ms: float | None = None
    prompt_tokens: int = 0
    completion_tokens: int = 0


def aggregate(records: list[LLMCallRecord]) -> dict:
    """按模型聚合首字延迟、总耗时与 Token 消耗。"""
    by_model: dict[str, dict] = {}
    for r in records:
        e = by_model.setdefault(
            r.model,
            {"calls": 0, "first_token_ms": [], "total_ms": [], "prompt_tokens": 0, "completion_tokens": 0},
        )
        e["calls"] += 1
        if r.first_token_ms is not None:
            e["first_token_ms"].append(r.first_token_ms)
        if r.total_ms is not None:
            e["total_ms"].append(r.total_ms)
        e["prompt_tokens"] += r.prompt_tokens
        e["completion_tokens"] += r.completion_tokens

    out: dict[str, dict] = {}
    for model, e in by_model.items():
        ft = e["first_token_ms"]
        tt = e["total_ms"]
        out[model] = {
            "calls": e["calls"],
            "avg_first_token_ms": round(sum(ft) / len(ft), 1) if ft else None,
            "avg_total_ms": round(sum(tt) / len(tt), 1) if tt else None,
            "prompt_tokens": e["prompt_tokens"],
            "completion_tokens": e["completion_tokens"],
        }
    return out
