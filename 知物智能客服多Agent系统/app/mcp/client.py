"""MCP 客户端：Agent 工具通过 stdio 调用独立 MCP 服务，换真实系统时 Agent 端零改动。"""

import json
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.config import PROJECT_ROOT, get_settings


def _server_env() -> dict[str, str]:
    settings = get_settings()
    return {
        **os.environ,
        "SECRET_KEY": settings.secret_key,
        "MYSQL_HOST": settings.mysql_host,
        "MYSQL_PORT": str(settings.mysql_port),
        "MYSQL_USER": settings.mysql_user,
        "MYSQL_PASSWORD": settings.mysql_password,
        "MYSQL_DB": settings.mysql_db,
        "PYTHONPATH": str(PROJECT_ROOT),
    }


async def call_mcp_tool(module: str, tool_name: str, arguments: dict) -> dict:
    """async 异步不需要等响应返回 启动指定 MCP 服务子进程并调用工具，返回 JSON 结果。"""
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", f"app.mcp_servers.{module}"],
        env=_server_env(),
        cwd=str(PROJECT_ROOT),
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments)

    text_parts = [
        item.text for item in result.content if getattr(item, "text", None)
    ]
    raw = "".join(text_parts).strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"ok": True, "raw": raw}
