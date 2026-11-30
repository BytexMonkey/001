"""回归机制：Prompt 或模型变更后全量重跑，关键指标低于基线阈值时告警。"""
from __future__ import annotations

from . import config


def check_regression(
    baseline: dict,
    candidate: dict,
    threshold: float | None = None,
) -> dict:
    threshold = threshold if threshold is not None else config.BASELINE_THRESHOLD
    b_total = float(baseline.get("weighted_total") or 0)
    c_total = float(candidate.get("weighted_total") or 0)
    b_means = baseline.get("means") or {}
    c_means = candidate.get("means") or {}
    dims = sorted(set(b_means.keys()) | set(c_means.keys()))
    deltas = {
        d: round(float(c_means.get(d) or 0) - float(b_means.get(d) or 0), 3)
        for d in dims
    }
    ratio = (c_total / b_total) if b_total else 1.0
    passed = ratio >= threshold
    warnings: list[str] = []
    if not passed:
        warnings.append(f"加权总分 {c_total:.3f} 相对基线 {b_total:.3f} 为 {ratio:.3f}，低于阈值 {threshold}")
    for d, delta in deltas.items():
        if delta < -0.5:
            warnings.append(f"维度 {d} 下降 {delta:.2f}")
    return {
        "passed": passed,
        "baseline_total": round(b_total, 3),
        "candidate_total": round(c_total, 3),
        "ratio": round(ratio, 4),
        "threshold": threshold,
        "deltas": deltas,
        "warnings": warnings,
    }
