"""初始化 MySQL 表结构。"""

from app.db import init_db
from app.config import get_settings


if __name__ == "__main__":
    settings = get_settings()
    init_db()
    print(f"已初始化数据库 {settings.mysql_db} 的表结构")
