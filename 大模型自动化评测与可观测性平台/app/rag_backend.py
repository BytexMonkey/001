"""被测系统客户端：仅通过 HTTP 调独立运行的 RAG 服务，与 RAG 项目完全解耦。"""
from __future__ import annotations

import json
import time

import httpx

from . import config
from .observability import RAGCallRecord


class RAGClient:
    def __init__(self):
        self.base_url = config.RAG_BASE_URL.rstrip("/")

    async def ask(
        self,
        question: str,
        top_k: int | None = None,
        threshold: float | None = None,
        model: str | None = None,
        record: RAGCallRecord | None = None,
        system_prompt: str | None = None,
    ) -> tuple[str, list[dict], RAGCallRecord]:
        rec = record or RAGCallRecord(model=model or config.CANDIDATE_MODEL)
        body: dict = {"question": question}
        if top_k is not None:
            body["top_k"] = top_k
        if threshold is not None:
            body["threshold"] = threshold
        t0 = time.perf_counter()
        rec.input_text = json.dumps(body, ensure_ascii=False)
        try:
            async with httpx.AsyncClient(timeout=180) as client:
                resp = await client.post(f"{self.base_url}/ask", json=body)
                resp.raise_for_status()
                data = resp.json()
            rec.total_ms = round((time.perf_counter() - t0) * 1000, 1)
            rec.output_text = data.get("answer", "")
            rec.status = "ok"
        except Exception as exc:  # noqa: BLE001
            rec.total_ms = round((time.perf_counter() - t0) * 1000, 1)
            rec.status = "error"
            rec.error = str(exc)
            raise
        return data["answer"], data.get("sources", []), rec


def get_backend() -> RAGClient:
    return RAGClient()
