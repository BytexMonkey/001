"""多轮对话记忆：会话 ID 维护缓存，近几轮作为上下文注入。

- 用 session_id 隔离不同会话；
- 只保留近 N 轮，控制上下文长度；
- 权重区分：最近 3 轮保留较完整内容，更早的轮次压缩回答原文，
  只留实体/主题信息，避免冗长回答挤占上下文窗口。
"""

from __future__ import annotations
from . import config

class ConversationMemory:
    def __init__(self, max_turns: int | None = None):
        self.max_turns = max_turns or config.MEMORY_TURNS
        self.recent = 3                     # 最近几轮保留完整回答
        self.old_answer_cap = 80            # 更早轮次回答的截断长度
        self.sessions: dict[str, list[dict]] = {}

    def add(self, session_id: str, question: str, answer: str) -> None:
        turns = self.sessions.setdefault(session_id, [])
        turns.append({"q": question, "a": answer})
        self.sessions[session_id] = turns[-self.max_turns:]

    def context(self, session_id: str) -> str:
        turns = self.sessions.get(session_id, [])
        if not turns:
            return ""
        lines: list[str] = []
        n = len(turns)
        for i, t in enumerate(turns):
            # 最近 recent 轮完整，更早轮次压缩回答
            is_recent = i >= n - self.recent
            a = t["a"] if is_recent else self._condense(t["a"])
            lines.append(f"问：{t['q']}\n答：{a}")
        return "\n".join(lines)

    def _condense(self, text: str) -> str:
        text = " ".join(text.split())
        if len(text) <= self.old_answer_cap:
            return text
        return text[: self.old_answer_cap] + "…"

    def clear(self, session_id: str) -> None:
        self.sessions.pop(session_id, None)
