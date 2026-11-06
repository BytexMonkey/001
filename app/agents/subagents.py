"""四个专项子 Agent：各挂自己需要的工具，避免单 Agent Prompt Fatigue。"""

from langchain.agents import create_agent

from app.agents.llm import get_llm
from app.agents.prompts import (
    ORDER_AGENT_PROMPT,
    RAG_AGENT_PROMPT,
    SMALLTALK_AGENT_PROMPT,
    TICKET_AGENT_PROMPT,
)
from app.tools.order_tools import get_order, get_order_status, list_orders, request_refund
from app.tools.rag_tools import search_knowledge_base
from app.tools.ticket_tools import close_ticket, create_ticket, get_ticket, list_tickets


def _agent(model, tools, prompt, name):
    return create_agent(model, tools, system_prompt=prompt, name=name)


def build_rag_agent():
    return _agent(get_llm(), [search_knowledge_base], RAG_AGENT_PROMPT, "rag_agent")


def build_order_agent():
    return _agent(
        get_llm(),
        [list_orders, get_order, request_refund, get_order_status],
        ORDER_AGENT_PROMPT,
        "order_agent",
    )


def build_ticket_agent():
    return _agent(
        get_llm(),
        [create_ticket, list_tickets, get_ticket, close_ticket],
        TICKET_AGENT_PROMPT,
        "ticket_agent",
    )


def build_smalltalk_agent():
    return _agent(get_llm(), [], SMALLTALK_AGENT_PROMPT, "smalltalk_agent")
