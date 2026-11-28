"""The helper tools behind the shell scripts."""
import asyncio
import json

import pytest
from google.adk.events import Event
from google.adk.sessions.sqlite_session_service import SqliteSessionService
from google.genai import types

import tools.cost_report as cost_report
from tools.connect_antigravity import connect


async def saved_run(path):
    svc = SqliteSessionService(str(path))
    s = await svc.create_session(app_name="airline_team", user_id="user")
    for author, t_in, t_out in [("disruption_agent", 1000, 200), ("rebooking_planner", 5000, 1500),
                                ("rebooking_executor", 2000, 800)]:
        ev = Event(author=author, invocation_id="i1", content=types.Content(role="model", parts=[types.Part(text="x")]),
                   usage_metadata=types.GenerateContentResponseUsageMetadata(
                       prompt_token_count=t_in, candidates_token_count=t_out, total_token_count=t_in + t_out))
        await svc.append_event(s, ev)


def test_cost_report_per_agent(tmp_path, monkeypatch, capsys):
    path = tmp_path / "sessions.db"
    asyncio.run(saved_run(path))
    monkeypatch.setattr(cost_report, "SESSIONS", path)
    monkeypatch.setattr(cost_report, "AGENT_MODEL", {"disruption_agent": "gemini-2.5-flash-lite",
                        "rebooking_planner": "gemini-2.5-flash", "policy_check": None,
                        "rebooking_executor": "gemini-2.5-flash-lite"})
    monkeypatch.setattr(cost_report, "STRONG_MODEL", "gemini-2.5-flash")
    monkeypatch.setattr("sys.argv", ["cost_report.py"])
    assert cost_report.main() == 0
    out = capsys.readouterr().out
    planner = next(l for l in out.splitlines() if l.startswith("rebooking_planner"))
    assert "5,000" in planner and "$ 0.0052" in planner      # 5000*0.30/1e6 + 1500*2.50/1e6
    assert "plain code, no AI" in out


def test_cost_report_without_sessions(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cost_report, "SESSIONS", tmp_path / "none.db")
    monkeypatch.setattr("sys.argv", ["cost_report.py"])
    assert cost_report.main() == 1
    assert "No saved chats yet" in capsys.readouterr().out


def test_connect_antigravity_keeps_other_servers_and_backs_up(tmp_path):
    cfg = tmp_path / "mcp_config.json"
    cfg.write_text(json.dumps({"mcpServers": {"bigquery": {"serverUrl": "https://bigquery.googleapis.com/mcp"}}}))
    backup = connect(cfg, "http://localhost:8080/mcp")
    data = json.loads(cfg.read_text())
    assert set(data["mcpServers"]) == {"bigquery", "lions-rock-airways"}
    assert json.loads(backup.read_text())["mcpServers"].keys() == {"bigquery"}
    assert connect(tmp_path / "new" / "mcp_config.json") is None


def test_speaker_assets():
    from pathlib import Path
    import importlib.util
    root = Path(__file__).resolve().parent.parent
    spec = importlib.util.spec_from_file_location("warm_run", root / "speaker/warm_run.py")
    spec.loader.exec_module(importlib.util.module_from_spec(spec))          # imports resolve
    deploy = (root / "speaker/deploy-cloudrun.sh").read_text(encoding="utf-8")
    assert "--no-allow-unauthenticated" in deploy
    assert " --allow-unauthenticated" not in deploy.replace("--no-allow-unauthenticated", "")
