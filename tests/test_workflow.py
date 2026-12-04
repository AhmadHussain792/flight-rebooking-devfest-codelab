"""End to end, offline: real MCP server over HTTP, real ADK workflow, scripted models."""
import asyncio
import importlib.util
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from fake_llm import ScriptedLlm
from server import db

ROOT = Path(__file__).resolve().parent.parent
TPE_PLAN = {
    "assignments": [
        {"booking_ref": "BK1044", "from_flight": "LR318", "new_flight": "LR320", "reason": "Gold member"},
        {"booking_ref": "BK1047", "from_flight": "LR318", "new_flight": "LR320", "reason": "Gold member"},
    ],
    "not_fitting": [],
    "summary": "Two Gold members to LR320.",
}


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def airline_server(tmp_path_factory):
    """One real MCP server for the module (ADK keeps MCP sessions alive between runs)."""
    port, path = free_port(), tmp_path_factory.mktemp("srv") / "airline.db"
    db.reset(path)
    env = {**os.environ, "PORT": str(port), "AIRLINE_DB": str(path), "NO_COLOR": "1"}
    proc = subprocess.Popen([sys.executable, "-m", "server.main"], cwd=ROOT, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
            break
        except OSError:
            time.sleep(0.1)
    yield f"http://127.0.0.1:{port}/mcp", path
    proc.terminate()
    proc.wait(timeout=10)


@pytest.fixture
def server(airline_server, monkeypatch):
    url, path = airline_server
    monkeypatch.setenv("AIRLINE_DB", str(path))
    db.reset(path)
    import agents.config as cfg
    monkeypatch.setattr(cfg, "MCP_URL", url)
    monkeypatch.setattr(cfg.AIRLINE_SERVER, "url", url)
    return url


def load(path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def team_with(monkeypatch, executor_path, small_steps, strong_steps):
    """The real airline_team workflow with scripted models and a chosen executor.py (shipped or checkpoint)."""
    import agents.team as team
    executor = load(executor_path, "executor_under_test")
    monkeypatch.setattr(team, "executor_agent", executor.executor_agent)
    small, strong = ScriptedLlm(small_steps, model="small"), ScriptedLlm(strong_steps, model="strong")
    return team.airline_team(small, strong), small, strong


async def start(wf):
    svc = InMemorySessionService()
    runner = Runner(app_name="t", node=wf, session_service=svc)
    s = await svc.create_session(app_name="t", user_id="u")
    return runner, s.id


async def run(runner, session_id, message=None, parts=None):
    content = types.Content(role="user", parts=parts or [types.Part(text=message)])
    events = []

    async def collect():
        async for ev in runner.run_async(user_id="u", session_id=session_id, new_message=content):
            events.append(ev)

    try:
        await asyncio.wait_for(collect(), timeout=60)
    except TimeoutError:
        seen = [(e.author, [f.name for f in e.get_function_calls()], [r.name for r in e.get_function_responses()]) for e in events]
        raise AssertionError(f"workflow run timed out; events so far: {seen}")
    return events


def confirmations(events):
    return [fc for ev in events for fc in ev.get_function_calls() if fc.name == "adk_request_confirmation"]


def answer(fc, ok):
    return types.Part(function_response=types.FunctionResponse(
        id=fc.id, name="adk_request_confirmation", response={"confirmed": ok}))


def requests_in_db():
    with db.connect() as c:
        return [tuple(r) for r in c.execute("SELECT booking_ref, new_flight, status FROM rebooking_requests ORDER BY 1")]


DISRUPTION_STEPS = [("call", [("get_disrupted_flights", {"after_time": "19:00"})]), ("text", "LR318: BK1043-BK1060")]
# The model asks for both bookings at once; the Executor keeps only the first call each time,
# so the second one comes on the next model call (one approval card at a time in adk web).
EXEC_STEPS = [("call", [("rebook_passenger", {"booking_ref": "BK1044", "new_flight": "LR320", "reason": "Gold member"}),
                        ("rebook_passenger", {"booking_ref": "BK1047", "new_flight": "LR320", "reason": "Gold member"})]),
              ("call", [("rebook_passenger", {"booking_ref": "BK1047", "new_flight": "LR320", "reason": "Gold member"})]),
              ("text", "Filed 2 requests.")]


def partial_plan_ok(plan):
    """TPE_PLAN covers only two bookings; mark the rest as not fitting so the policy check can pass."""
    refs = [f"BK{n}" for n in range(1043, 1061) if n not in (1044, 1047, 1055)]
    return {**plan, "not_fitting": [{"booking_ref": r, "from_flight": "LR318", "reason": "no seat"} for r in refs]}


@pytest.mark.anyio
async def test_shipped_executor_has_no_approval_yet(server, monkeypatch):
    wf, small, strong = team_with(monkeypatch, "agents/executor.py", DISRUPTION_STEPS + EXEC_STEPS,
                                  [("plan", partial_plan_ok(TPE_PLAN))])
    runner, sid = await start(wf)
    events = await run(runner, sid, "Signal 8 is up. Handle flight LR318 only.")
    assert not confirmations(events)
    assert requests_in_db() == [("BK1044", "LR320", "PENDING_APPROVAL"), ("BK1047", "LR320", "PENDING_APPROVAL")]


@pytest.mark.anyio
async def test_step4_executor_waits_for_a_person(server, monkeypatch):
    wf, small, strong = team_with(monkeypatch, "checkpoints/step4/agents/executor.py", DISRUPTION_STEPS + EXEC_STEPS,
                                  [("plan", partial_plan_ok(TPE_PLAN))])
    runner, sid = await start(wf)
    asks = confirmations(await run(runner, sid, "Signal 8 is up. Handle flight LR318 only."))
    assert [a.args["originalFunctionCall"]["args"]["booking_ref"] for a in asks] == ["BK1044"]  # one card
    assert requests_in_db() == []                               # paused: nothing written yet
    asks = confirmations(await run(runner, sid, parts=[answer(asks[0], True)]))       # approve -> next card
    assert [a.args["originalFunctionCall"]["args"]["booking_ref"] for a in asks] == ["BK1047"]
    await run(runner, sid, parts=[answer(asks[0], False)])                          # reject
    assert requests_in_db() == [("BK1044", "LR320", "PENDING_APPROVAL")]
    # After each pause ADK rebuilds the Executor's input from the first chat message, so the plan
    # must reach it through its instruction, on every model call.
    exec_calls = small.requests[len(DISRUPTION_STEPS):]
    assert len(exec_calls) == 3
    assert all('"BK1047"' in r.config.system_instruction or "'BK1047'" in r.config.system_instruction
               for r in exec_calls)


async def tool_names(agent):
    names = []
    for ts in agent.tools:
        names += [t.name for t in await ts.get_tools()]
        await ts.close()
    return sorted(names)


@pytest.mark.anyio
async def test_least_privilege_per_agent(server):
    from agents.planner import planner_agent
    shipped = load("agents/disruption.py", "shipped_disruption").disruption_agent("x")
    step3 = load("checkpoints/step3/agents/disruption.py", "step3_disruption").disruption_agent("x")
    step4_exec = load("checkpoints/step4/agents/executor.py", "step4_executor").executor_agent("x")
    assert len(await tool_names(shipped)) == 4                      # before step 3: no filter, sees everything
    assert await tool_names(step3) == ["get_affected_passengers", "get_disrupted_flights"]
    assert await tool_names(planner_agent("x")) == ["find_available_seats", "get_affected_passengers", "load_mcp_resource"]
    assert await tool_names(step4_exec) == ["rebook_passenger"]     # voucher tool not offered by the server yet


@pytest.mark.anyio
async def test_overbooked_plan_goes_back_to_planner(server, monkeypatch):
    bad = partial_plan_ok(TPE_PLAN)
    bad = {**bad, "assignments": bad["assignments"] + [
        {"booking_ref": r["booking_ref"], "from_flight": "LR318", "new_flight": "LR320", "reason": "forced"}
        for r in bad["not_fitting"][:6]], "not_fitting": bad["not_fitting"][6:]}   # 8 people, 7 seats
    wf, small, strong = team_with(monkeypatch, "agents/executor.py", DISRUPTION_STEPS + EXEC_STEPS,
                                  [("plan", bad), ("plan", partial_plan_ok(TPE_PLAN))])
    runner, sid = await start(wf)
    events = await run(runner, sid, "Signal 8 is up. Handle flight LR318 only.")
    retry_input = strong.requests[-1].contents[-1].parts[0].text
    assert "LR320 over capacity (8 > 7)" in retry_input
    texts = " ".join(p.text for e in events if e.content for p in e.content.parts if p.text)
    assert "Policy Check FAIL" in texts and "Policy Check PASS" in texts
    assert len(requests_in_db()) == 2


@pytest.mark.anyio
async def test_approving_some_cards_runs_those_calls(server, monkeypatch):
    """Step 4 tells attendees to answer a few cards and move on: approved calls must still run."""
    wf, small, strong = team_with(monkeypatch, "checkpoints/step4/agents/executor.py", DISRUPTION_STEPS + EXEC_STEPS,
                                  [("plan", partial_plan_ok(TPE_PLAN))])
    runner, sid = await start(wf)
    asks = confirmations(await run(runner, sid, "Signal 8 is up. Handle flight LR318 only."))
    assert len(asks) == 1
    next_asks = confirmations(await run(runner, sid, parts=[answer(asks[0], True)]))
    assert len(next_asks) == 1                                  # the next card is waiting; leave it
    assert requests_in_db() == [("BK1044", "LR320", "PENDING_APPROVAL")]
