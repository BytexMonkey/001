"""异步 Ollama 客户端：流式调用，采集首字延迟、总耗时与 Token 消耗，带失败重试。"""
from __future__ import annotations

import asyncio
import json
import time

import httpx

from . import config
from .observability import LLMCallRecord


async def complete(
    messages: list[dict],
    *,
    model: str | None = None,
    temperature: float | None = None,
    json_mode: bool = False,
    scenario: str = "judge",
    record: LLMCallRecord | None = None,
) -> str:
    model = model or config.JUDGE_MODEL
    temp = config.JUDGE_TEMPERATURE if temperature is None else temperature
    rec = record or LLMCallRecord(model=model, scenario=scenario)
    body: dict = {
        "model": model,
        "messages": messages,
        "stream": True,
        "options": {"temperature": temp},
    }
    if json_mode:
        body["format"] = "json"
    rec.input_text = json.dumps(messages, ensure_ascii=False)
    last_err: Exception | None = None
    for attempt in range(config.RETRY_TIMES):
        try:
            text = await _stream(body, rec)
            rec.output_text = text
            rec.status = "ok"
            return text
        except (httpx.HTTPError, json.JSONDecodeError, KeyError) as exc:
            last_err = exc
            await asyncio.sleep(1.0 * (attempt + 1))
    rec.status = "error"
    rec.error = str(last_err)
    raise RuntimeError(f"Ollama 调用失败: {last_err}")


async def _stream(body: dict, rec: LLMCallRecord) -> str:
    t0 = time.perf_counter()
    first_token: float | None = None
    chunks: list[str] = []
    prompt_tokens = completion_tokens = 0
    async with httpx.AsyncClient(timeout=180) as client:
        async with client.stream(
            "POST", f"{config.OLLAMA_BASE_URL}/api/chat", json=body
        ) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line.strip():
                    continue
                obj = json.loads(line)
                content = (obj.get("message") or {}).get("content", "")
                if content and first_token is None:
                    first_token = time.perf_counter()
                if content:
                    chunks.append(content)
                if obj.get("done"):
                    prompt_tokens = obj.get("prompt_eval_count", 0)
                    completion_tokens = obj.get("eval_count", 0)
    rec.model = body["model"]
    rec.first_token_ms = round((first_token - t0) * 1000, 1) if first_token else None
    rec.total_ms = round((time.perf_counter() - t0) * 1000, 1)
    rec.prompt_tokens = prompt_tokens
    rec.completion_tokens = completion_tokens
    return "".join(chunks)
