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
| 0 | Before you start | 1 | – | tickable checklist |
| 1 | Setup: clone, setup.sh, install + sign in agy, two tabs | 5 | – | where things run / who pays (click) |
| 2 | Start the airline MCP server | 4 | – | server explorer: tables, 4 tools (read/write), policy resource |
| 3 | First agent: Disruption | 4 | agy: give it only its two read tools (`tool_filter`) | pick an agent → only its tools light up |
| 4 | Full team + human approval | 9 | agy: require human confirmation on `rebook_passenger` | workflow stepper with policy loop; approval gate with/without; planted passengers incl. trap |
| 5 | Trace + cost | 5 | – | clickable trace waterfall; cost per agent, right-sized vs all-strong toggle |
| 6 | New tool, no agent change | 3 | agy: write `issue_hotel_voucher` in the server | tools/list before vs after |
| 7 | Clean up | 1 | – | – |
| ★ | Bonus: ask agy about the data via MCP | – | – | two clients, one server |

Three `agy` prompts total (free tier is rate-limited).

## What the repo must match (decided while building the page)
- Checkpoints are named after the page step they complete: `checkpoints/step3` (Disruption filter),
  `step4` (team + approval), `step6` (voucher tool). No step5 checkpoint: tracing adds no code.
- Repo ships all four team members from the start; only `TODO(agy)` gaps are missing.
- New script `run-agents.sh`: runs `adk web --port 8000 agents` with chat sessions saved to SQLite
  (so `tools/cost_report.py` can read a finished run); `--trace` adds `--otel_to_cloud`.
- Executor's `McpToolset` allow-list = `["rebook_passenger", "issue_hotel_voucher"]`; the step-4 prompt adds
  `require_confirmation=True` to that toolset, so voucher calls need approval too.
- Status values used by the step-6 prompt: flights.status `CANCELLED`; rebooking_requests.status `APPROVED`;
  hotel_vouchers.status `ISSUED`.
- Step 4 run shows ~45 confirmation cards (one per passenger): attendees approve 3, reject 1, move on.
  Steps 5–6 scope to LR318 to keep card counts small.
- New script `cleanup.sh` (name still a placeholder).

## Left to the builder
Exact wording, visual details, placeholder outputs, file/function names consistent with the build spec.
