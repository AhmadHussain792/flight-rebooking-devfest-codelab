"""The airline's business tools. Each one is a plain function; server/main.py publishes them over MCP."""
import json

MAX_ROWS = 40  # keep tool outputs small: big outputs waste tokens and confuse agents


def compact(data) -> str:
    """Compact JSON, the shape every tool returns."""
    return json.dumps(data, separators=(",", ":"), ensure_ascii=False)
