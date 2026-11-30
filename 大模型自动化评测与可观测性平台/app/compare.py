"""多模型 / Prompt 横向对比：同一评测集跑多个配置，产出排行榜与对比图。"""
from __future__ import annotations

import time

from . import config
from .dashboard import render_comparison
from .runner import run_evaluation


async def run_comparison(
    configs: list[dict],
    dataset: str | None = None,
    *,
    judge_model: str | None = None,
    samples: int | None = None,
    persist: bool = True,
) -> dict:
    """configs: [{name, model, system_prompt?}]。返回按加权总分降序的排行榜。"""
    results = []
    for cfg in configs:
        s = await run_evaluation(
            dataset=dataset,
            candidate_model=cfg["model"],
            judge_model=judge_model,
            samples=samples,
            system_prompt=cfg.get("system_prompt"),
            version_name=cfg["name"],
            dataset_name="compare",
            persist=persist,
        )
        results.append(
            {
                "name": cfg["name"],
                "model": cfg["model"],
                "run_id": s["run_id"],
                "weighted_total": s["weighted_total"],
                "means": s["means"],
                "bad_case_count": s["bad_case_count"],
                "usage": s["usage"],
            }
        )
    results.sort(key=lambda x: x["weighted_total"], reverse=True)
    ts = time.strftime("%Y%m%d%H%M%S")
    chart = render_comparison(
        [{"name": r["name"], "total": r["weighted_total"]} for r in results],
        config.OUTPUT_DIR / f"comparison_{ts}.png",
    )
    return {"leaderboard": results, "chart": chart}
