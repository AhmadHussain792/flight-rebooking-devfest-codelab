"""Tokens and approximate cost per agent for the latest airline_team run.

    uv run tools/cost_report.py              # latest session of the airline_team app
    uv run tools/cost_report.py --app disruption

Reads the chat sessions that ./run-agents.sh saves in .adk/sessions.db.
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agents.config import SMALL_MODEL, STRONG_MODEL  # noqa: E402

SESSIONS = ROOT / ".adk" / "sessions.db"

# USD per 1M tokens (input, output), standard text pricing on Agent Platform (Vertex AI).
# CHECK BEFORE THE EVENT against https://cloud.google.com/vertex-ai/generative-ai/pricing
PRICES = {
    "gemini-3.5-flash-lite": (0.30, 2.50),
    "gemini-3.1-flash-lite": (0.25, 1.50),
    "gemini-2.5-flash-lite": (0.10, 0.40),
    "gemini-3-flash": (0.50, 3.00),
    "gemini-3.5-flash": (1.50, 9.00),
    "gemini-2.5-flash": (0.30, 2.50),
}
PRICES_CHECKED = "2026-11-28 (from secondary sources; confirm on the official page)"

# Which model each team member runs on (see agents/*.py).
AGENT_MODEL = {
    "disruption_agent": SMALL_MODEL,
    "rebooking_planner": STRONG_MODEL,
    "policy_check": None,  # plain Python: no model, no tokens
    "rebooking_executor": SMALL_MODEL,
}


def cost(model: str | None, tokens_in: int, tokens_out: int) -> float | None:
    if model is None:
        return 0.0
    price = PRICES.get(model)
    if price is None:
        return None
    return tokens_in / 1e6 * price[0] + tokens_out / 1e6 * price[1]


async def latest_usage(app: str) -> tuple[str, dict[str, list[int]]]:
    from google.adk.sessions.sqlite_session_service import SqliteSessionService

    svc = SqliteSessionService(str(SESSIONS))
    sessions = (await svc.list_sessions(app_name=app)).sessions
    if not sessions:
        raise LookupError
    latest = max(sessions, key=lambda s: s.last_update_time)
    full = await svc.get_session(app_name=app, user_id=latest.user_id, session_id=latest.id)
    usage: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0])  # in, out, model calls
    for ev in full.events:
        u = ev.usage_metadata
        if u and ev.author != "user":
            row = usage[ev.author]
            row[0] += u.prompt_token_count or 0
            row[1] += (u.candidates_token_count or 0) + (u.thoughts_token_count or 0)
            row[2] += 1
    return latest.id, usage


def money(x: float | None) -> str:
    return "  price?" if x is None else f"${x:7.4f}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--app", default="airline_team")
    args = ap.parse_args()
    if not SESSIONS.exists():
        print("❌ No saved chats yet. Start the chat with ./run-agents.sh, run the team once, then try again.")
        return 1
    try:
        session_id, usage = asyncio.run(latest_usage(args.app))
    except LookupError:
        print(f"❌ No runs of {args.app} yet. Run the team in adk web first.")
        return 1

    print(f"\nCost of the latest {args.app} run (session {session_id[:8]})\n")
    print(f"{'Agent':<20} {'Model':<24} {'Calls':>5} {'Tokens in':>10} {'Tokens out':>10} {'Cost':>9} {'All strong':>11}")
    print("-" * 95)
    total = total_strong = 0.0
    names = list(AGENT_MODEL) + [a for a in usage if a not in AGENT_MODEL]
    for agent in names:
        t_in, t_out, calls = usage.get(agent, [0, 0, 0])
        model = AGENT_MODEL.get(agent, SMALL_MODEL)
        c = cost(model, t_in, t_out)
        strong = cost(STRONG_MODEL if model else None, t_in, t_out)
        total += c or 0
        total_strong += strong or 0
        label = model or "plain code, no AI"
        print(f"{agent:<20} {label:<24} {calls:>5} {t_in:>10,} {t_out:>10,} {money(c):>9} {money(strong):>11}")
    print("-" * 95)
    print(f"{'Total':<20} {'':<24} {'':>5} {'':>10} {'':>10} {money(total):>9} {money(total_strong):>11}")
    print(f"\n'All strong' = the same tokens if every agent used {STRONG_MODEL}.")
    print(f"Prices: USD per 1M tokens, checked {PRICES_CHECKED}. Approximate.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
