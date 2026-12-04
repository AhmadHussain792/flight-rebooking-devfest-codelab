# Part 2 attendee page — design (approved 2026-11-28)

## Intent
One web page attendees follow during the 25–30 min hands-on airline session (Typhoon Signal 8,
Lion's Rock Airways) at DevFest HK 2026. Slow pace. Most attendees are not daily coders.
Each concept is taught as: plain-English explanation → small interactive visual (mind-map style:
click to expand / step through) → copy-paste block (shell command or exact `agy` prompt).
Part 1 (weather + calendar) is out of scope.

## Change vs build spec
Spec said "attendees run, they don't write; Antigravity never on the critical path". Now:
attendees **write the key code with the Antigravity CLI (`agy`)** in Cloud Shell. The repo ships
with small marked gaps (`# TODO(agy)`) that the prompts fill. Every prompt names one file and
ends with "do not change other files". Every `agy` step has a skip path:
`cp -r checkpoints/stepN/* .` (covers rate limits, sign-in failure, bad edits).

## Look
- Base: deck + mind map — light grey bg (#f6f7f9-ish), ink #17212f, outlined white cards.
- Google four colours: blue #4285F4, red #EA4335, yellow #FBBC04, green #34A853 as accents;
  pastel tints as fills (as in the deck's service boxes). One colour per step.
- Font: "Google Sans", "Google Sans Text", then system stack. Code: monospace.
- Small credit "Developed by GDGoC: PolyU" in sidebar corner + footer.
- Spaced out; never cramped.

## Constraints
- Single self-contained HTML file, offline, no CDN.
- Copy buttons on every code block. Code blocks hold only shell commands or `agy` prompts.
- "You should see" outputs are clearly-marked placeholders until the repo exists.

## Steps (~30 min)
| # | Step | Min | Writes code? | Visual |
|---|---|---|---|---|
| 0 | Get Google Cloud ready (before the session): console terms, claim credits, create project, link billing, Cloud Shell + `gcloud config set project` | 10, at home | – | tickable checklist |
| 1 | Setup: clone, setup.sh, install + sign in agy, two tabs | 5 | – | where things run / who pays (click) |
| 2 | Start the airline MCP server | 4 | – | server explorer: tables, 4 tools (read/write), policy resource |
| 3 | First agent: Disruption | 4 | agy: give it only its two read tools (`tool_filter`) | pick an agent → only its tools light up |
| 4 | Full team + human approval | 9 | agy: require human confirmation on `rebook_passenger` | workflow stepper with policy loop; approval gate with/without; planted passengers incl. trap |
| 5 | Trace + cost | 5 | – | clickable trace waterfall; cost per agent, right-sized vs all-strong toggle |
| 6 | New tool, no agent change | 3 | agy: write `issue_hotel_voucher` in the server | tools/list before vs after |
| 7 | Clean up | 1 | – | – |

Three `agy` prompts total (free tier is rate-limited).

## What the repo does (built 2026-11-28, same repo)
- Checkpoints are named after the page step they complete: `checkpoints/step3` (Disruption filter),
  `step4` (+ approval on the Executor), `step6` (+ voucher tool). Each includes the earlier ones. No step5.
- All four team members ship from the start; only the `TODO(agy)` gaps are missing (`agents/disruption.py`,
  `agents/executor.py`, `server/tools/vouchers.py`).
- `run-agents.sh` runs `adk web --port 8000 --session_service_uri sqlite:///.adk/sessions.db apps`
  (the `apps/` folder holds the two chat apps `disruption` and `airline_team`; team code lives in `agents/`).
  `--trace` adds `--otel_to_cloud`. stdin is detached so adk web never stops to ask about telemetry.
- Executor allow-list = `["rebook_passenger", "issue_hotel_voucher"]`; the step-4 prompt adds
  `require_confirmation=True` to that toolset, so voucher calls need approval too.
- Status values: flights `SCHEDULED`/`DELAYED`/`CANCELLED`; bookings `CONFIRMED`/`REBOOKED`;
  rebooking_requests `PENDING_APPROVAL` (the only value software writes); hotel_vouchers `ISSUED`.
  A voucher is refused while the booking has a `PENDING_APPROVAL` or `APPROVED` request.
- Step 4 shows one card per proposed rebooking (45): approve 3, reject 1. Steps 5-6 scope to LR318.
  Step 6 reruns LR318: the Planner skips bookings that already have a request; the Executor gives the
  rest a voucher.
- `cleanup.sh` stops ports 8080 and 8000 and prints how to delete the project.

## Changes 2026-12-04
- Removed the bonus ("one server, two apps"): `connect-antigravity.sh`, `tools/connect_antigravity.py`, the
  `clients` visual, and the delay follow-up (`delay-flight.sh`, `tools/delay_flight.py`). The server still
  reports `DELAYED` flights. The time goes back to steps 3-6.
- No project is handed out: step 0 now walks attendees through claiming the credits, creating their own project,
  linking billing and pointing Cloud Shell at it. `setup.sh` checks billing first and prints the link to fix it.
- Antigravity is switched on in Hong Kong for attendees. Primary sign-in is Google OAuth; the fallback is
  "Use a Google Cloud project" (bills the attendee's credits). Leave `agy` with `/exit`.
- Everything stays in Cloud Shell.
- Step 5 reads the trace in adk web (Events -> Traces). Cloud Trace gets one sentence, no step or link.
- The Executor asks for one approval at a time (`one_call_at_a_time` keeps the first tool call per model reply):
  adk web hides the other cards once one is answered, until the session is reloaded.

## Left to the builder
Exact wording, visual details, placeholder outputs, file/function names consistent with the build spec.
