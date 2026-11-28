"""Add the airline server to the Antigravity CLI's MCP config. Used by ./connect-antigravity.sh.

Keeps every server already in the file and backs the file up first.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

CONFIG = Path(os.environ.get("AGY_MCP_CONFIG", Path.home() / ".gemini" / "config" / "mcp_config.json"))
NAME = "lions-rock-airways"
URL = os.environ.get("MCP_URL", "http://localhost:8080/mcp")


def connect(config: Path = CONFIG, url: str = URL) -> Path | None:
    """Write the entry. Returns the backup path, or None if there was no file before."""
    backup = None
    data: dict = {}
    if config.exists():
        backup = config.with_name(f"{config.name}.bak-{datetime.now():%Y%m%d-%H%M%S}")
        shutil.copy2(config, backup)
        text = config.read_text(encoding="utf-8").strip()
        data = json.loads(text) if text else {}
    data.setdefault("mcpServers", {})[NAME] = {"serverUrl": url}
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return backup


def main() -> int:
    try:
        backup = connect()
    except json.JSONDecodeError:
        print(f"❌ {CONFIG} is not valid JSON, so it was left alone. Rename it and run this again.")
        return 1
    if backup:
        print(f"✅ Backed up your old settings to {backup}")
    print(f"✅ Antigravity will use the airline server at {URL} (settings: {CONFIG})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
