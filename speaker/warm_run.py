"""Headless run of the airline team with every confirmation approved, traced to Cloud Trace.

Used by speaker/warm-run.sh. Saves the session where tools/cost_report.py looks for it.
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from google.adk.runners import Runner  # noqa: E402
from google.adk.sessions.sqlite_session_service import SqliteSessionService  # noqa: E402
from google.adk.telemetry.google_cloud import get_gcp_exporters  # noqa: E402
from google.adk.telemetry.setup import maybe_set_otel_providers  # noqa: E402
from google.genai import types  # noqa: E402
from opentelemetry import trace  # noqa: E402

from agents.team import airline_team  # noqa: E402

CONFIRM = "adk_request_confirmation"


async def main(prompt: str) -> int:
    maybe_set_otel_providers([get_gcp_exporters(enable_cloud_tracing=True, enable_cloud_logging=True)])
    (ROOT / ".adk").mkdir(exist_ok=True)
    svc = SqliteSessionService(str(ROOT / ".adk" / "sessions.db"))
    runner = Runner(app_name="airline_team", node=airline_team(), session_service=svc)
    session = await svc.create_session(app_name="airline_team", user_id="speaker")
    message = types.Content(role="user", parts=[types.Part(text=prompt)])
    for round_no in range(150):  # the Executor asks for one approval at a time, so one round per booking
        asks = []
        async for ev in runner.run_async(user_id="speaker", session_id=session.id, new_message=message):
            for part in (ev.content.parts if ev.content else []) or []:
                if part.text and not part.thought:
                    print(f"[{ev.author}] {part.text[:400]}")
            asks += [fc for fc in ev.get_function_calls() if fc.name == CONFIRM]
        if not asks:
            break
        print(f"--- approving {len(asks)} tool call(s) (round {round_no + 1})")
        message = types.Content(role="user", parts=[
            types.Part(function_response=types.FunctionResponse(id=fc.id, name=CONFIRM, response={"confirmed": True}))
            for fc in asks])
    provider = trace.get_tracer_provider()
    if hasattr(provider, "force_flush"):
        provider.force_flush()
    print(f"\nDone. Session {session.id}. Traces appear in Cloud Trace within a few minutes.")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "Signal 8 is up. Handle all cancelled evening departures.")))
