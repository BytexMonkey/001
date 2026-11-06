#!/usr/bin/env bash
# 启动项目本地 MySQL：root 免密，端口 3307，数据目录在 /tmp（ASCII 路径，重启后自动重新初始化）。
set -euo pipefail

DATADIR="${MYSQL_DEV_DATADIR:-/tmp/mysql-agent-kf-data}"
MYSQLD="${MYSQLD:-/usr/local/mysql/bin/mysqld}"
MYSQL="${MYSQL:-/usr/local/mysql/bin/mysql}"

if [ ! -d "$DATADIR/mysql" ]; then
  echo "初始化数据目录 $DATADIR ..."
  mkdir -p "$DATADIR"
  "$MYSQLD" --initialize-insecure --datadir="$DATADIR"
fi

if "$MYSQL" -h 127.0.0.1 -P 3307 -u root -e "SELECT 1" >/dev/null 2>&1; then
  echo "MySQL 已在运行（127.0.0.1:3307）"
else
  echo "启动 MySQL（127.0.0.1:3307）..."
  nohup "$MYSQLD" --datadir="$DATADIR" --port=3307 \
    --socket=/tmp/mysql-agent-kf.sock \
    --pid-file="$DATADIR/mysqld.pid" \
    --log-error="$DATADIR/error.log" \
    --bind-address=127.0.0.1 --mysqlx=OFF \
    >/tmp/mysql-agent-kf.out 2>&1 &
  for _ in $(seq 1 30); do
    "$MYSQL" -h 127.0.0.1 -P 3307 -u root -e "SELECT 1" >/dev/null 2>&1 && break
    sleep 1
  done
fi

"$MYSQL" -h 127.0.0.1 -P 3307 -u root \
  -e "CREATE DATABASE IF NOT EXISTS zhishi_cs CHARACTER SET utf8mb4;"
"$MYSQL" -h 127.0.0.1 -P 3307 -u root \
  -e "CREATE DATABASE IF NOT EXISTS zhishi_cs_test CHARACTER SET utf8mb4;"
echo "就绪：root 免密，127.0.0.1:3307，数据库 zhishi_cs / zhishi_cs_test"
