"""订单 MCP 服务：查询、退款状态机、越权校验。"""

from mcp.server.fastmcp import FastMCP
from sqlalchemy import select

from app.db import get_session_factory
from app.models import Order, Refund


mcp = FastMCP("order-service")

REFUND_ALLOWED_FROM = {"shipped", "completed"}


class PermissionDenied(Exception):
    """越权访问异常。"""


def ensure_owner(resource_user_id: int, user_id: int) -> None:
    if resource_user_id != user_id:
        raise PermissionDenied("无权访问")


def refund_decision(status: str) -> tuple[bool, str]:
    """退款状态机：只允许 shipped/completed 发起退款，并拦截重复、跳步请求。"""
    if status == "refunding":
        return False, "退款处理中，请勿重复申请"
    if status == "refunded":
        return False, "该订单已完成退款"
    if status not in REFUND_ALLOWED_FROM:
        return False, f"订单当前状态为「{status}」，不可发起退款"
    return True, ""


def _order_dict(order: Order) -> dict:
    return {
        "id": order.id,
        "order_no": order.order_no,
        "product": order.product,
        "amount": float(order.amount),
        "status": order.status,
        "created_at": order.created_at.isoformat() if order.created_at else "",
    }


def list_orders(user_id: int) -> dict:
    db = get_session_factory()()
    try:
        rows = db.execute(
            select(Order).where(Order.user_id == user_id).order_by(Order.id.desc())
        ).scalars().all()
        return {"ok": True, "orders": [_order_dict(o) for o in rows]}
    finally:
        db.close()


def get_order(user_id: int, order_id: int) -> dict:
    db = get_session_factory()()
    try:
        order = db.get(Order, order_id)
        if order is None:
            return {"ok": False, "error": "订单不存在"}
        ensure_owner(order.user_id, user_id)
        return {"ok": True, "order": _order_dict(order)}
    finally:
        db.close()


def get_order_status(user_id: int, order_id: int) -> dict:
    result = get_order(user_id, order_id)
    if not result.get("ok"):
        return result
    return {"ok": True, "order_id": order_id, "status": result["order"]["status"]}


def request_refund(user_id: int, order_id: int, reason: str) -> dict:
    db = get_session_factory()()
    try:
        order = db.get(Order, order_id)
        if order is None:
            return {"ok": False, "error": "订单不存在"}
        ensure_owner(order.user_id, user_id)

        allowed, message = refund_decision(order.status)
        if not allowed:
            return {"ok": False, "error": message}

        order.status = "refunding"
        db.add(
            Refund(order_id=order.id, user_id=user_id, reason=reason, status="pending")
        )
        db.commit()
        return {"ok": True, "message": "退款申请已提交，正在处理", "status": "refunding"}
    finally:
        db.close()


mcp.tool()(list_orders)
mcp.tool()(get_order)
mcp.tool()(get_order_status)
mcp.tool()(request_refund)


if __name__ == "__main__":
    mcp.run()
