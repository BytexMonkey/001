import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.config import get_settings
from app.db import get_session_factory
from app.models import Order, User
from app.mcp_servers.order_server import (
    PermissionDenied,
    get_order,
    list_orders,
    request_refund,
)


@pytest.fixture(scope="session")
def db_ready():
    import pymysql

    settings = get_settings()
    try:
        conn = pymysql.connect(
            host=settings.mysql_host,
            port=settings.mysql_port,
            user=settings.mysql_user,
            password=settings.mysql_password,
            connect_timeout=3,
        )
        with conn.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{settings.mysql_db}` "
                "CHARACTER SET utf8mb4"
            )
        conn.close()
        from app.db import init_db

        init_db()
        return True
    except Exception as exc:  # pragma: no cover
        pytest.skip(f"MySQL 不可用：{exc}")


def test_order_service_flow(db_ready):
    db = get_session_factory()()
    username = f"u{uuid.uuid4().hex[:10]}"
    try:
        user = User(username=username, phone="13800000000", password_hash="x")
        db.add(user)
        db.commit()
        db.refresh(user)

        db.add_all(
            [
                Order(
                    user_id=user.id,
                    order_no=f"O{uuid.uuid4().hex[:10]}",
                    product="门锁",
                    amount=Decimal("1299.00"),
                    status="completed",
                ),
                Order(
                    user_id=user.id,
                    order_no=f"O{uuid.uuid4().hex[:10]}",
                    product="摄像头",
                    amount=Decimal("399.00"),
                    status="paid",
                ),
            ]
        )
        db.commit()

        orders = db.execute(
            select(Order).where(Order.user_id == user.id)
        ).scalars().all()

        result = list_orders(user.id)
        assert result["ok"] and len(result["orders"]) == 2

        completed_id = next(o.id for o in orders if o.status == "completed")
        refund = request_refund(user.id, completed_id, "不想要了")
        assert refund["ok"] and refund["status"] == "refunding"
        duplicate = request_refund(user.id, completed_id, "再申请一次")
        assert not duplicate["ok"] and "重复" in duplicate["error"]

        with pytest.raises(PermissionDenied):
            get_order(999999, completed_id)
    finally:
        db.close()
