"""初始化数据库：MySQL 建库建表（无 MySQL 密码时自动退化为 SQLite）。"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import config
from app.storage import Base, init_db


def main() -> None:
    url = config.DATABASE_URL
    if url.startswith("mysql"):
        from sqlalchemy.engine import make_url

        u = make_url(url)
        import pymysql

        conn = pymysql.connect(
            host=u.host or "127.0.0.1",
            port=u.port or 3306,
            user=u.username,
            password=u.password or "",
            charset="utf8mb4",
        )
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{u.database}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        conn.close()
        print(f"数据库 {u.database} 已就绪")
    init_db(url)
    print("已建表:", ", ".join(sorted(Base.metadata.tables.keys())))


if __name__ == "__main__":
    main()
