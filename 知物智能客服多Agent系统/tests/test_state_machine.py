import pytest

from app.mcp_servers.order_server import (
    PermissionDenied as OrderDenied,
    ensure_owner as order_ensure_owner,
    refund_decision,
)
from app.mcp_servers.ticket_server import (
    PermissionDenied as TicketDenied,
    ensure_owner as ticket_ensure_owner,
)


def test_refund_allowed_from_completed():
    assert refund_decision("completed") == (True, "")


def test_refund_allowed_from_shipped():
    assert refund_decision("shipped") == (True, "")


def test_refund_duplicate_blocked():
    ok, message = refund_decision("refunding")
    assert not ok and "重复" in message


def test_refund_jump_from_paid_blocked():
    ok, message = refund_decision("paid")
    assert not ok and "不可发起退款" in message


def test_refund_after_refunded_blocked():
    ok, message = refund_decision("refunded")
    assert not ok and "已完成退款" in message


def test_owner_mismatch_raises():
    with pytest.raises(OrderDenied):
        order_ensure_owner(1, 2)
    with pytest.raises(TicketDenied):
        ticket_ensure_owner(1, 2)
