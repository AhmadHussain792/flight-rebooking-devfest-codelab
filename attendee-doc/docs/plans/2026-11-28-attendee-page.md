# Part 2 Attendee Page Implementation Plan

> **Update 2026-12-04:** the bonus section, its `clients` visual and `connect-antigravity.sh` were removed, and step 0 became the Google Cloud setup. See the design doc's "Changes 2026-12-04". The tasks below are kept as the original plan.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A single offline HTML page that walks attendees through the 30-min airline hands-on: explanation → interactive visual → copy block, per step.

**Architecture:** One `index.html` with inline CSS and vanilla JS. Content per step is plain HTML sections; each visual is a small self-contained widget (inline SVG or DOM) initialised by one JS function keyed off `data-viz="<name>"`. A Python check script asserts the page's structural guarantees.

**Tech Stack:** HTML, CSS, vanilla JS, inline SVG. Python 3 (stdlib only) for the checker.

**Spec:** `attendee-doc/docs/2026-11-28-attendee-page-design.md` (plus the Claude Doc build spec for names: tools, scripts, tables, planted cases).

## Global Constraints
- Single file, no external requests: no `http(s)://` in `src`/`href` for CSS/JS/fonts/images.
- Google colours: blue #4285F4, red #EA4335, yellow #FBBC04, green #34A853; ink #17212f; bg #f6f7f9.
- Font stack starts `"Google Sans", "Google Sans Text"`; code in monospace.
- Every `<pre class="copy">` has a copy button; code blocks contain only shell commands or `agy` prompts.
- Every `agy` prompt names one file and ends with "Do not change other files."
- Every step 1–6 ends with a skip/catch-up block `cp -r checkpoints/stepN/* .` (N = 2..6 as applicable).
- Credit text exactly "Developed by GDGoC: PolyU", small, in sidebar and footer.
- Placeholders for unknown output are visibly marked `PLACEHOLDER`.
- Names from build spec, verbatim: `get_disrupted_flights`, `get_affected_passengers`, `find_available_seats`, `rebook_passenger`, `issue_hotel_voucher`, `setup.sh`, `check.sh`, `run-server.sh`, `reset.sh`, `delay-flight.sh`, `enable-vouchers.sh`, `adk web`, `--otel_to_cloud`, `tools/cost_report.py`, flights LR101/LR205/LR318.

## Review Focus
- Narrow screen (phone/half laptop): sidebar collapses, visuals fit width without horizontal scroll.
- Copy button where `navigator.clipboard` is unavailable (file:// or http): falls back to `execCommand('copy')`.
- Keyboard-only use: every interactive visual node is a `<button>` and reachable by Tab.
- `prefers-reduced-motion`: animations off.
- Clicking visuals repeatedly / out of order never leaves a widget in a broken state (each has a reset).

---

### Task 1: Checker + page shell

**Files:**
- Create: `attendee-doc/tests/check_page.py`
- Create: `attendee-doc/index.html`

**Interfaces:**
- Produces: CSS tokens `--blue --red --yellow --green --ink --bg --line --muted` and `--c` (step colour) per `<section class="step" data-color=...>`; JS helpers `initCopy()`, `initNav()`, registry `VIZ = { name: (el) => void }` run on every `[data-viz]`.

- [ ] Step 1: Write `check_page.py` asserting: file exists; no external `src=`/`href=` URLs for assets; sections with ids `before, setup, server, agent, team, trace, newtool, cleanup, bonus` exist; every `pre.copy` count == copy-button count (or buttons injected by JS: assert `initCopy` present); "Developed by GDGoC: PolyU" appears ≥ 2 times; each step section from `setup` to `newtool` contains `checkpoints/step` or is `setup`; every block containing `agy` prompt text (`class="copy prompt"`) contains "Do not change other files."
- [ ] Step 2: Run `python attendee-doc/tests/check_page.py` → FAIL (no file).
- [ ] Step 3: Build shell: header, sticky left nav with minutes, footer credit, step skeletons with the five parts, copy JS with clipboard fallback, reduced-motion CSS, responsive breakpoint at 900px.
- [ ] Step 4: Run checker → structural tests that don't need content pass; content ones fail.

### Task 2: Content + visuals for steps 0–3
Visuals: `checklist` (tick, persists in localStorage), `where` (laptop / Cloud Shell / your project / Antigravity account — click shows what runs there and who pays), `server` (expandable tree: tables, tools read/write coloured, policy resource), `privilege` (pick agent → its tools light up; others dim with "blocked").
Step 3 `agy` prompt edits `agents/disruption.py` `tool_filter`.
- [ ] Write content; run checker; open in browser and click every node.

### Task 3: Content + visuals for step 4
Visuals: `workflow` (Next/Back/Reset stepper; Policy Check can fail → loop to Planner, max 2), `approval` (toggle with/without gate; without = writes go straight to bookings), `passengers` (5 planted cases as cards; trap note shows "treated as data").
`agy` prompt edits `agents/executor.py` to require confirmation on `rebook_passenger`.
- [ ] Write content; run checker; click through.

### Task 4: Content + visuals for steps 5–7 + bonus
Visuals: `trace` (waterfall of spans; click span → tokens/time), `cost` (bars per agent; toggle right-sized vs all-strong; placeholder numbers marked), `tools` (tools/list before/after enable), `clients` (two apps → one server).
Step 6 `agy` prompt edits `server/tools/vouchers.py` to implement `issue_hotel_voucher`.
- [ ] Write content; run checker → all PASS; manual check at 1400px and 400px widths.
