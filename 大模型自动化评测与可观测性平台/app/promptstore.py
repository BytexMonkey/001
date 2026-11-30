"""Prompt 版本库：记录每版模板、参数与对应评测得分，支持任意两版对比。"""
from __future__ import annotations

import json
import time
from pathlib import Path

from . import config


class PromptStore:
    def __init__(self, root: str | Path | None = None):
        self.root = Path(root) if root else config.PROMPT_DIR
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, name: str) -> Path:
        return self.root / f"{name}.json"

    def register(self, name: str, template: str, params: dict | None = None) -> dict:
        path = self._path(name)
        versions = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        data = {
            "version": f"v{len(versions) + 1}",
            "template": template,
            "params": params or {},
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "metrics": None,
        }
        versions.append(data)
        path.write_text(
            json.dumps(versions, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return data

    def get(self, name: str, version: str | None = None) -> dict | None:
        path = self._path(name)
        if not path.exists():
            return None
        versions = json.loads(path.read_text(encoding="utf-8"))
        if version is None:
            return versions[-1] if versions else None
        for v in versions:
            if v["version"] == version:
                return v
        return None

    def update_metrics(self, name: str, version: str, metrics: dict) -> None:
        path = self._path(name)
        versions = json.loads(path.read_text(encoding="utf-8"))
        for v in versions:
            if v["version"] == version:
                v["metrics"] = metrics
                break
        path.write_text(
            json.dumps(versions, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def compare(self, name: str, v1: str, v2: str) -> dict:
        a, b = self.get(name, v1), self.get(name, v2)
        if not a or not b:
            raise ValueError(f"版本不存在: {v1} / {v2}")
        ma, mb = a.get("metrics") or {}, b.get("metrics") or {}
        dims = sorted(set(ma.keys()) | set(mb.keys()))
        return {
            "name": name,
            "v1": v1,
            "v2": v2,
            "metrics_v1": ma,
            "metrics_v2": mb,
            "delta": {d: round(mb.get(d, 0) - ma.get(d, 0), 3) for d in dims},
        }
