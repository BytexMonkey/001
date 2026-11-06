"""图状态：messages 之外扩展 last_agent（路由粘性）与 route（本轮去向）。"""

from typing import Annotated, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class CustomerState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    last_agent: str
    route: str
