"""StateGraph 组装：Router 用 Command(goto) 语义分发到子 Agent。"""

from langchain_core.messages import AIMessage
from langgraph.graph import END, START, StateGraph

from app.agents.router import route_node
from app.agents.state import CustomerState
from app.agents.subagents import (
    build_order_agent,
    build_rag_agent,
    build_smalltalk_agent,
    build_ticket_agent,
)


def _human_handoff(state):
    return {
        "messages": [
            AIMessage(content="已为您转接人工客服，请稍候，客服会尽快与您联系。")
        ],
        "route": "human",
        "last_agent": "human",
    }


def _route_to_agent(state) -> str:
    route = state.get("route") or "smalltalk"
    if route not in {"rag", "order", "ticket", "smalltalk", "human"}:
        return "smalltalk"
    return route


def build_graph(checkpointer=None):
    graph = StateGraph(CustomerState)

    graph.add_node("router", route_node)
    graph.add_node("rag", build_rag_agent())
    graph.add_node("order", build_order_agent())
    graph.add_node("ticket", build_ticket_agent())
    graph.add_node("smalltalk", build_smalltalk_agent())
    graph.add_node("human", _human_handoff)

    graph.add_edge(START, "router")
    graph.add_conditional_edges(
        "router",
        _route_to_agent,
        {
            "rag": "rag",
            "order": "order",
            "ticket": "ticket",
            "smalltalk": "smalltalk",
            "human": "human",
        },
    )
    for name in ("rag", "order", "ticket", "smalltalk", "human"):
        graph.add_edge(name, END)

    return graph.compile(checkpointer=checkpointer)
