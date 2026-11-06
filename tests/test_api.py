import uuid

import pytest
from fastapi.testclient import TestClient

from app.api.main import app
from app.config import get_settings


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


def test_register_login_health(db_ready):
    username = f"u{uuid.uuid4().hex[:10]}"
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        registered = client.post(
            "/api/auth/register",
            json={"username": username, "password": "pass123456"},
        )
        assert registered.status_code == 201

        login = client.post(
            "/api/auth/token",
            data={"username": username, "password": "pass123456"},
        )
        assert login.status_code == 200
        assert login.json()["token_type"] == "bearer"

        wrong = client.post(
            "/api/auth/token",
            data={"username": username, "password": "wrongpass"},
        )
        assert wrong.status_code == 401
