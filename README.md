# Lion's Rock Airways

Hands-on code for **Building Agentic AI Systems with Google Cloud MCP and Vertex AI**, DevFest Hong Kong 2026.

> **Scenario**
> It is Friday 17:40 and Typhoon Signal No. 8 is up. Lion's Rock Airways (fictional) cancels every departure after
> 19:00: three flights, 60 passengers, and only 45 free seats tomorrow morning. You run an airline MCP server and a
> small team of AI agents that sorts it out, with you approving every change.

Follow the attendee page step by step: **https://ahmadhussain792.github.io/flight-rebooking-devfest-codelab/**
(source: `attendee-doc/index.html`). Everything runs in your own Cloud Shell, in a Google Cloud project you create
yourself and pay for with the event credits: step 0 on the page walks through it (project, billing, Cloud Shell).

## Quick start (Cloud Shell)

```bash
git clone https://github.com/AhmadHussain792/flight-rebooking-devfest-codelab.git
cd flight-rebooking-devfest-codelab
./setup.sh            # project + billing check, APIs, packages, database, .env (about 2 minutes)
./run-server.sh       # Tab 1: the airline MCP server on localhost:8080
./check.sh            # Tab 2: everything green?
./run-agents.sh       # Tab 2: the agents' web chat on port 8000 (Web Preview)
```

## What is in here

| Path | What it is |
|---|---|
| `server/` | The airline MCP server (MCP Python SDK, Streamable HTTP). Four tools, one policy resource, SQLite data from `server/db/seed.sql`. |
| `server/tools/vouchers.py` | The hotel voucher tool you write with Antigravity in step 6. Hidden until `./enable-vouchers.sh`. |
| `agents/` | The team: `disruption.py`, `planner.py`, `policy_check.py` (plain Python, no AI), `executor.py`, wired together in `team.py` as an ADK 2 `Workflow`. |
| `apps/` | What `adk web` shows: `disruption` (one agent) and `airline_team` (the whole team). |
| `checkpoints/` | Catch-up copies: `cp -r checkpoints/stepN/* .` finishes step N for you (step3, step4, step6). |
| `tools/` | Helpers behind the scripts, and `cost_report.py` (tokens and cost per agent). |
| `speaker/` | Stage demos: Cloud Run deploy (IAM only), BigQuery copy for the managed MCP demo, warm-up run. |
| `attendee-doc/` | The attendee page. Edit `attendee-doc/src/`, then `python attendee-doc/build.py`. |

## The team

```
request -> Disruption Agent -> Rebooking Planner -> Policy Check --pass--> Executor -> you approve each write
             (small model)       (strong model)     (plain code)  \--fail, max 2--> back to the Planner
```

| Member | Model | MCP tools it may use |
|---|---|---|
| Disruption Agent | small | `get_disrupted_flights`, `get_affected_passengers` |
| Rebooking Planner | strong | `get_affected_passengers`, `find_available_seats`, the policy resource |
| Policy Check | none | reads facts; checks capacity, no upgrades, groups together, connections first |
| Executor | small | `rebook_passenger`, `issue_hotel_voucher` (once the server offers it); every call needs your approval |

## Scripts

| Script | Does |
|---|---|
| `setup.sh` | Checks the project and its billing, turns on the APIs, installs packages, seeds the database, picks working models, writes `.env`. Safe to re-run. |
| `check.sh` | About 10 seconds: project, billing, APIs, a Gemini test call, server with the right number of tools, database. |
| `run-server.sh` | Starts the MCP server and prints every call as it arrives. |
| `run-agents.sh [--trace]` | Starts `adk web` on port 8000; `--trace` sends traces to Cloud Trace. |
| `reset.sh` | Puts the airline data back to Friday 17:40. Never touches `.env`. |
| `enable-vouchers.sh` | Restarts the server with the voucher tool on (`--off` to undo). |
| `cleanup.sh` | Stops everything and shows how to delete the project. |

Terminal fallback if Web Preview misbehaves: `uv run adk run apps/disruption`.

## For speakers

```bash
speaker/warm-run.sh                 # one full run with auto-approval, an hour before, so traces are ready
speaker/deploy-cloudrun.sh          # the same server on Cloud Run, IAM authentication only
speaker/load-bigquery.sh            # copy the data into BigQuery for the managed BigQuery MCP demo
```

## Developing

```bash
uv sync
uv run pytest            # offline: real MCP server, real workflow, scripted models
```

Versions are pinned in `pyproject.toml` and `uv.lock` (google-adk 2.15.1, mcp 2.3.0).

Developed by GDGoC: PolyU.
