"""Policy Check: plain Python, no AI. Rules that must never be broken are checked by code, not by a model.

It reads facts through the same MCP server the agents use, so every check is visible in Tab 1.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

from google.adk import Event
from google.adk.agents.context import Context
from mcp.client import Client

from agents import config

MAX_RETRIES = 2
UPGRADE_WORDS = re.compile(r"\b(upgrade|business|first class|premium)\b", re.IGNORECASE)


@dataclass
class Facts:
    """What the airline's systems say right now."""
    bookings: dict[str, dict] = field(default_factory=dict)     # booking_ref -> passenger row (+ from_flight)
    destination: dict[str, str] = field(default_factory=dict)   # cancelled flight -> destination
    seats: dict[str, list[dict]] = field(default_factory=dict)  # destination -> flights with seats, earliest first


def check_plan(plan: dict, facts: Facts) -> list[str]:
    """Return every rule the plan breaks. An empty list means it passes."""
    problems: list[str] = []
    assignments = plan.get("assignments") or []
    not_fitting = plan.get("not_fitting") or []
    placed = {a["booking_ref"]: a for a in assignments}
    waiting = {n["booking_ref"] for n in not_fitting}

    seen = Counter([a["booking_ref"] for a in assignments] + [n["booking_ref"] for n in not_fitting])
    problems += [f"{ref} appears {n} times; list each booking once." for ref, n in seen.items() if n > 1]

    in_scope = {a["from_flight"] for a in assignments} | {n["from_flight"] for n in not_fitting}
    for ref in seen:
        b = facts.bookings.get(ref)
        if b is None:
            problems.append(f"{ref} is not a booking on any cancelled flight in the plan.")
        elif b["booking_status"] != "CONFIRMED":
            problems.append(f"{ref} is {b['booking_status']}: leave it out.")
        elif b.get("rebooking"):
            problems.append(f"{ref} already has a rebooking request ({b['rebooking']}): leave it out.")
    for ref, b in facts.bookings.items():
        if (b["from_flight"] in in_scope and b["booking_status"] == "CONFIRMED" and not b.get("rebooking")
                and ref not in seen):
            problems.append(f"{ref} on {b['from_flight']} is missing: put it in assignments or not_fitting.")

    # 1. No flight over capacity, and only later flights to the same place.
    free = {f["flight_no"]: f["seats_free"] for flights in facts.seats.values() for f in flights}
    for flight, n in Counter(a["new_flight"] for a in assignments).items():
        if flight not in free:
            problems.append(f"{flight} is not a later flight with free seats.")
        elif n > free[flight]:
            problems.append(f"{flight} over capacity ({n} > {free[flight]}).")
    for a in assignments:
        dest = facts.destination.get(a["from_flight"])
        same_place = {f["flight_no"] for f in facts.seats.get(dest, [])}
        if dest and a["new_flight"] in free and a["new_flight"] not in same_place:
            problems.append(f"{a['booking_ref']} is going to {dest}, but {a['new_flight']} flies elsewhere.")

    # 2. No cabin upgrades.
    for a in assignments:
        if UPGRADE_WORDS.search(a.get("reason", "")):
            problems.append(f"{a['booking_ref']}: no cabin upgrades during disruption rebooking.")

    # 3. Groups never split.
    groups: dict[str, list[str]] = defaultdict(list)
    for ref, b in facts.bookings.items():
        if b.get("group_id") and ref in seen:
            groups[b["group_id"]].append(ref)
    for gid, refs in groups.items():
        where = {placed[r]["new_flight"] if r in placed else "no seat" for r in refs}
        if len(where) > 1:
            problems.append(f"Group {gid} is split ({', '.join(sorted(where))}). Keep the group together.")

    # 4. Connections placed first: on the earliest flight with seats.
    for ref, b in facts.bookings.items():
        if ref in seen and b.get("connecting_flight"):
            options = facts.seats.get(facts.destination.get(b["from_flight"], ""), [])
            earliest = options[0]["flight_no"] if options else None
            if ref in waiting:
                problems.append(f"{ref} has a connection ({b['connecting_flight']}) and must get a seat first.")
            elif ref in placed and earliest and placed[ref]["new_flight"] != earliest:
                problems.append(f"{ref} has a connection and must go on the earliest flight, {earliest}.")
    return problems


async def gather_facts(plan: dict, url: str | None = None) -> Facts:
    """Ask the airline MCP server for the facts the rules need."""
    facts = Facts()
    rows = (plan.get("assignments") or []) + (plan.get("not_fitting") or [])
    flights = {x["from_flight"] for x in rows}
    async with Client(url or config.MCP_URL) as client:
        disrupted = _json(await client.call_tool("get_disrupted_flights", {"after_time": "00:00"}))
        facts.destination = {f["flight_no"]: f["destination"] for f in disrupted["flights"]}
        for flight in sorted(flights):
            people = _json(await client.call_tool("get_affected_passengers", {"flight_no": flight}))
            for p in people["passengers"]:
                facts.bookings[p["booking_ref"]] = {**p, "from_flight": flight}
        for dest in sorted({facts.destination[f] for f in flights if f in facts.destination}):
            seats = _json(await client.call_tool("find_available_seats", {"destination": dest}))
            facts.seats[dest] = seats["flights"]
    return facts


def _json(result) -> dict:
    return json.loads(result.content[0].text)


def _as_dict(plan) -> dict:
    if hasattr(plan, "model_dump"):
        return plan.model_dump()
    if isinstance(plan, str):
        return json.loads(plan)
    return dict(plan or {})


async def policy_check(ctx: Context, node_input) -> Event:
    """Workflow node: pass the plan on, send it back to the Planner, or stop after two retries."""
    plan = _as_dict(node_input if node_input else ctx.state.get("plan"))
    retries = int(ctx.state.get("policy_retries", 0))
    problems = check_plan(plan, await gather_facts(plan))
    if not problems:
        n, w = len(plan.get("assignments") or []), len(plan.get("not_fitting") or [])
        return Event(route="pass", output=plan, state={"policy_retries": 0},
                     message=f"Policy Check PASS: {n} rebookings, {w} without a seat.")
    listed = "\n".join(f"- {p}" for p in problems[:15])
    if retries < MAX_RETRIES:
        return Event(
            route="retry",
            output=(f"Policy Check FAILED (try {retries + 1} of {MAX_RETRIES}). Fix these problems and send "
                    f"the whole plan again:\n{listed}\n\nYour previous plan:\n{json.dumps(plan)}"),
            state={"policy_retries": retries + 1},
            message=f"Policy Check FAIL, sent back to the Planner (try {retries + 1} of {MAX_RETRIES}):\n{listed}",
        )
    return Event(route="stop", state={"policy_retries": 0},
                 message=(f"Policy Check FAIL after {MAX_RETRIES} retries. Nothing was rebooked. "
                          f"A person needs to look at this:\n{listed}"))
