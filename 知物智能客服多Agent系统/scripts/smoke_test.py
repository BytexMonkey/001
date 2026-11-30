"""端到端冒烟测试：跑通 Router -> 子 Agent -> MCP/ RAG 的完整链路。"""

import asyncio
import uuid

from langchain_core.messages import HumanMessage
from sqlalchemy import select

from app.agents.graph import build_graph
from app.config import get_settings
from app.db import get_session_factory, init_db
from app.memory import checkpointer_context
from app.models import User
from scripts.seed import seed_database


async def run_smoke():
    settings = get_settings()
    init_db()
    seed_database()

    db = get_session_factory()()
    user = db.execute(select(User).where(User.username == "demo")).scalar_one()
    db.close()

    async with checkpointer_context() as checkpointer:
        graph = build_graph(checkpointer=checkpointer)
        config = {
            "configurable": {
                "thread_id": f"smoke-{uuid.uuid4().hex[:8]}",
                "user_id": user.id,
            }
        }

        queries = [
            "你好",
            "门锁怎么开锁？",
            "帮我查一下我的订单",
            "我想把最近的那个门锁订单退款",
            "帮我报修，门锁指纹不灵敏",
            "转人工",
        ]
        for query in queries:
            result = await graph.ainvoke(
                {"messages": [HumanMessage(content=query)]}, config
            )
            messages = result.get("messages") or []
            reply = messages[-1].content if messages else ""
            print(f"\n[Q] {query}\n[route={result.get('route')}] {reply}")


if __name__ == "__main__":
    asyncio.run(run_smoke())
