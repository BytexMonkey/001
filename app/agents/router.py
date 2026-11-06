"""Router：只做一次 LLM 意图分类，不带工具；含路由粘性判断。"""

import json
import re

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.llm import get_llm
from app.agents.prompts import ROUTER_SYSTEM


INTENTS = {"product", "order", "ticket", "smalltalk", "human"}
STICKY_WORDS = {
    "确认",
    "好的",
    "行",
    "可以",
    "嗯",
    "好",
    "是",
    "对",
    "不要了",
    "不喜欢",
    "换一个",
    "继续",
    "取消",
    "退了",
}
FORCE_REROUTE_WORDS = {"转人工", "人工", "找人工", "人工客服", "人工服务", "呼叫人工"}


def extract_json(text: str) -> dict:
    text = (text or "").strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        text = match.group(0)
    return json.loads(text)


def normalize_intent(value) -> str:
    intent = str(value or "").strip().lower()
    return intent if intent in INTENTS else "smalltalk"


def classify_intent(message: str) -> dict:
    llm = get_llm()
    response = llm.invoke(
        [SystemMessage(content=ROUTER_SYSTEM), HumanMessage(content=message)]
    )
    try:
        data = extract_json(response.content)
        return {"intent": normalize_intent(data.get("intent")), "reason": data.get("reason", "")}
    except Exception:
        return {"intent": "smalltalk", "reason": "解析失败，兜底为闲聊"}


def is_sticky(message: str, last_agent: str) -> bool:
    """多轮中的短确认句延续上一轮子 Agent，避免打断进行中的流程。"""
    if not last_agent or last_agent == "human":
        return False
    text = (message or "").strip()
    if text in FORCE_REROUTE_WORDS:
        return False
    if text in STICKY_WORDS:
        return True
    return len(text) <= 4


def route_node(state, config=None):
    messages = state.get("messages") or []
    last_message = messages[-1].content if messages else ""
    last_agent = state.get("last_agent") or ""

    if is_sticky(last_message, last_agent):
        return {"route": last_agent}

    result = classify_intent(last_message)
    intent = result["intent"]
    return {"route": intent, "last_agent": intent}
