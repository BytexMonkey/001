"""订单类 LangChain 工具：Agent 通过 MCP 客户端调用订单服务。"""

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import tool

from app.mcp.client import call_mcp_tool


def _user_id(config: RunnableConfig) -> int:
    return int(config["configurable"]["user_id"])


@tool
async def list_orders(config: RunnableConfig) -> str:
    """查询当前用户的所有订单。"""
    result = await call_mcp_tool(
        "order_server", "list_orders", {"user_id": _user_id(config)}
    )
    if not result.get("ok"):
        return f"查询失败：{result.get('error', '未知错误')}"
    orders = result.get("orders", [])
    if not orders:
        return "您目前没有订单记录。"
    lines = [
        f"- 订单号 {o['order_no']}：{o['product']}，金额 {o['amount']} 元，状态 {o['status']}"
        for o in orders
    ]
    return "您的订单如下：\n" + "\n".join(lines)


@tool
async def get_order(order_id: int, config: RunnableConfig) -> str:
    """按订单 ID 查询单个订单详情。"""
    result = await call_mcp_tool(
        "order_server", "get_order", {"user_id": _user_id(config), "order_id": order_id}
    )
    if not result.get("ok"):
        return f"查询失败：{result.get('error', '未知错误')}"
    o = result["order"]
    return f"订单 {o['order_no']}：{o['product']}，金额 {o['amount']} 元，状态 {o['status']}"


@tool
async def request_refund(order_id: int, reason: str, config: RunnableConfig) -> str:
    """为指定订单发起退款申请，仅已发货或已完成的订单可退。"""
    result = await call_mcp_tool(
        "order_server",
        "request_refund",
        {"user_id": _user_id(config), "order_id": order_id, "reason": reason},
    )
    if not result.get("ok"):
        return f"退款申请失败：{result.get('error', '未知错误')}"
    return result.get("message", "退款申请已提交")


@tool
async def get_order_status(order_id: int, config: RunnableConfig) -> str:
    """查询指定订单的当前状态。"""
    result = await call_mcp_tool(
        "order_server",
        "get_order_status",
        {"user_id": _user_id(config), "order_id": order_id},
    )
    if not result.get("ok"):
        return f"查询失败：{result.get('error', '未知错误')}"
    return f"订单 {order_id} 当前状态：{result['status']}"
