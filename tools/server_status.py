"""Ask the running MCP server what it offers. Used by check.sh and run-agents.sh.

    uv run python -m tools.server_status          # prints the tool names, exit 1 if the server is down
"""
from __future__ import annotations

import asyncio
import os
import sys

from mcp.client import Client

URL = os.environ.get("MCP_URL", "http://localhost:8080/mcp")


async def tool_names(url: str = URL) -> list[str]:
    async with Client(url) as client:
        return [t.name for t in (await client.list_tools()).tools]


def main() -> int:
    try:
        names = asyncio.run(asyncio.wait_for(tool_names(), timeout=5))
    except Exception:
        print("down")
        return 1
    print(" ".join(names))
    return 0


if __name__ == "__main__":
    sys.exit(main())
