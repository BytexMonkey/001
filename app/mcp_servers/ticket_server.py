"""工单 MCP 服务：报修建单、查询、关闭，越权校验。"""

from mcp.server.fastmcp import FastMCP
from sqlalchemy import select

from app.db import get_session_factory
from app.models import Ticket


mcp = FastMCP("ticket-service")


class PermissionDenied(Exception):
    """越权访问异常。"""


def ensure_owner(resource_user_id: int, user_id: int) -> None:
    if resource_user_id != user_id:
        raise PermissionDenied("无权访问")


def _ticket_dict(ticket: Ticket) -> dict:
    return {
        "id": ticket.id,
        "category": ticket.category,
        "description": ticket.description,
        "status": ticket.status,
        "created_at": ticket.created_at.isoformat() if ticket.created_at else "",
    }


def create_ticket(user_id: int, category: str, description: str) -> dict:
    db = get_session_factory()()
    try:
        ticket = Ticket(
            user_id=user_id, category=category, description=description, status="open"
        )
        db.add(ticket)
        db.commit()
        db.refresh(ticket)
        return {"ok": True, "ticket": _ticket_dict(ticket)}
    finally:
        db.close()


def list_tickets(user_id: int) -> dict:
    db = get_session_factory()()
    try:
        rows = db.execute(
            select(Ticket).where(Ticket.user_id == user_id).order_by(Ticket.id.desc())
        ).scalars().all()
        return {"ok": True, "tickets": [_ticket_dict(t) for t in rows]}
    finally:
        db.close()


def get_ticket(user_id: int, ticket_id: int) -> dict:
    db = get_session_factory()()
    try:
        ticket = db.get(Ticket, ticket_id)
        if ticket is None:
            return {"ok": False, "error": "工单不存在"}
        ensure_owner(ticket.user_id, user_id)
        return {"ok": True, "ticket": _ticket_dict(ticket)}
    finally:
        db.close()


def close_ticket(user_id: int, ticket_id: int) -> dict:
    db = get_session_factory()()
    try:
        ticket = db.get(Ticket, ticket_id)
        if ticket is None:
            return {"ok": False, "error": "工单不存在"}
        ensure_owner(ticket.user_id, user_id)
        if ticket.status == "resolved":
            return {"ok": False, "error": "工单已关闭"}
        ticket.status = "resolved"
        db.commit()
        return {"ok": True, "message": "工单已关闭", "status": "resolved"}
    finally:
        db.close()


mcp.tool()(create_ticket)
mcp.tool()(list_tickets)
mcp.tool()(get_ticket)
mcp.tool()(close_ticket)


if __name__ == "__main__":
    mcp.run()
