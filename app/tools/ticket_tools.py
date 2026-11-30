"""工单类 LangChain 工具：Agent 通过 MCP 客户端调用工单服务。"""

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from app.mcp.client import call_mcp_tool


def _user_id(config: RunnableConfig) -> int:
    return int(config["configurable"]["user_id"])


@tool
async def create_ticket(
    category: str, description: str, config: RunnableConfig
) -> str:
    """为报修 / 安装 / 投诉创建一张工单，category 为工单类别。"""
    result = await call_mcp_tool(
        "ticket_server",
        "create_ticket",
        {
            "user_id": _user_id(config),
            "category": category,
            "description": description,
        },
    )
    if not result.get("ok"):
        return f"建单失败：{result.get('error', '未知错误')}"
    t = result["ticket"]
    return f"工单已创建，工单号 {t['id']}（类别：{t['category']}），我们会尽快处理。"


@tool
async def list_tickets(config: RunnableConfig) -> str:
    """查询当前用户的所有工单。"""
    result = await call_mcp_tool(
        "ticket_server", "list_tickets", {"user_id": _user_id(config)}
    )
    if not result.get("ok"):
        return f"查询失败：{result.get('error', '未知错误')}"
    tickets = result.get("tickets", [])
    if not tickets:
        return "您目前没有工单记录。"
    lines = [
        f"- 工单 {t['id']}：{t['category']}，描述 {t['description']}，状态 {t['status']}"
        for t in tickets
    ]
    return "您的工单如下：\n" + "\n".join(lines)


@tool
async def get_ticket(ticket_id: int, config: RunnableConfig) -> str:
    """按工单 ID 查询单个工单详情。"""
    result = await call_mcp_tool(
        "ticket_server",
        "get_ticket",
        {"user_id": _user_id(config), "ticket_id": ticket_id},
    )
    if not result.get("ok"):
        return f"查询失败：{result.get('error', '未知错误')}"
    t = result["ticket"]
    return f"工单 {t['id']}：{t['category']}，描述 {t['description']}，状态 {t['status']}"


@tool
async def close_ticket(ticket_id: int, config: RunnableConfig) -> str:
    """关闭指定工单。"""
    result = await call_mcp_tool(
        "ticket_server",
        "close_ticket",
        {"user_id": _user_id(config), "ticket_id": ticket_id},
    )
    if not result.get("ok"):
        return f"关闭失败：{result.get('error', '未知错误')}"
    return result.get("message", "工单已关闭")
