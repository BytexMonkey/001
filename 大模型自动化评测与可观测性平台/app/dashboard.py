"""Matplotlib 看板：版本趋势图与 Bad Case 分布图。"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

from . import config


def _setup_cjk_font() -> None:
    candidates = [
        "/Library/Fonts/Arial Unicode.ttf",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
    ]
    for path in candidates:
        if Path(path).exists():
            font_manager.fontManager.addfont(path)
            name = font_manager.FontProperties(fname=path).get_name()
            plt.rcParams["font.sans-serif"] = [name]
            break
    plt.rcParams["axes.unicode_minus"] = False


_setup_cjk_font()


def render_trend(versions: list[dict], out_path: str | Path) -> str:
    """versions: [{name, total}]，按顺序画折线图。"""
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    xs = [v["name"] for v in versions]
    ys = [v["total"] for v in versions]
    plt.figure(figsize=(8, 4))
    plt.plot(range(len(ys)), ys, marker="o")
    plt.xticks(range(len(xs)), xs)
    plt.ylim(0, 5)
    plt.title("版本趋势（加权总分）")
    plt.ylabel("加权总分")
    plt.xlabel("版本")
    for i, y in enumerate(ys):
        plt.text(i, y + 0.05, f"{y:.2f}", ha="center")
    plt.tight_layout()
    plt.savefig(out, dpi=120)
    plt.close()
    return str(out)


def render_badcase(bad_cases: list[dict], out_path: str | Path) -> str:
    """bad_cases: [{category}...]，按类别统计画柱状图。"""
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    for bc in bad_cases:
        cat = bc.get("category") or "未分类"
        counts[cat] = counts.get(cat, 0) + 1
    if not counts:
        return ""
    labels = list(counts.keys())
    values = [counts[k] for k in labels]
    plt.figure(figsize=(8, 4))
    plt.bar(labels, values)
    plt.title("Bad Case 分布")
    plt.ylabel("数量")
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    plt.savefig(out, dpi=120)
    plt.close()
    return str(out)


def render_comparison(configs: list[dict], out_path: str | Path) -> str:
    """configs: [{name, total}]，画横向对比柱状图（排行榜）。"""
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    names = [c["name"] for c in configs]
    totals = [c["total"] for c in configs]
    plt.figure(figsize=(8, max(3, 0.6 * len(names))))
    y = range(len(names))
    plt.barh(list(y), totals)
    plt.yticks(list(y), names)
    plt.xlim(0, 5)
    plt.title("模型 / Prompt 横向对比（加权总分）")
    plt.xlabel("加权总分")
    for i, t in enumerate(totals):
        plt.text(t + 0.03, i, f"{t:.2f}", va="center")
    plt.tight_layout()
    plt.savefig(out, dpi=120)
    plt.close()
    return str(out)
