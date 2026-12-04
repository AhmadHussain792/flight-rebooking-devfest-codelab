#!/usr/bin/env bash
# Quick health check (about 10 seconds). Floor helpers: run this first.
source "$(dirname "$0")/scripts/lib.sh"
problems=0
fail() { bad "$1"; info "Fix: $2"; problems=$((problems + 1)); }

PROJECT="$(env_get GOOGLE_CLOUD_PROJECT)"
if [ -n "$PROJECT" ] && [ "$PROJECT" = "$(gcloud config get-value project 2>/dev/null)" ]; then ok "Project $PROJECT"
elif [ -n "$PROJECT" ]; then fail "Cloud Shell is set to a different project than .env ($PROJECT)" "gcloud config set project $PROJECT"
else fail "No .env yet" "./setup.sh"; fi

if [ -n "$PROJECT" ]; then
  billing="$(timeout 8 gcloud billing projects describe "$PROJECT" --format='value(billingEnabled)' 2>/dev/null)"
  case "$billing" in
    True) ok "Billing is on" ;;
    False) fail "Billing is off for $PROJECT" "link your event credits: https://console.cloud.google.com/billing/linkedaccount?project=$PROJECT" ;;
    *) info "(could not read billing; skipped)" ;;
  esac
  enabled="$(timeout 10 gcloud services list --enabled --project "$PROJECT" --format='value(config.name)' 2>/dev/null)"
  missing=""
  for api in aiplatform cloudtrace logging telemetry; do
    grep -q "^$api.googleapis.com$" <<<"$enabled" || missing="$missing $api"
  done
  if [ -z "$missing" ]; then ok "APIs on"; else fail "APIs off:$missing" "./setup.sh"; fi
fi

if [ -d .venv ]; then
  if out="$(timeout 20 uv run python -m tools.models ping 2>&1)"; then ok "Gemini answers ($out)"
  else fail "Gemini test call failed: ${out:0:160}" "check billing, then ./setup.sh"; fi
else fail "Python packages not installed" "./setup.sh"; fi

want=4; [ -f .vouchers-enabled ] && want=5
tools="$(timeout 8 uv run python -m tools.server_status 2>/dev/null)"
count=$(wc -w <<<"$tools")
if [ "$tools" = "down" ] || [ -z "$tools" ]; then fail "MCP server is not running" "Tab 1: ./run-server.sh"
elif [ "$count" = "$want" ]; then ok "Server up with $count tools"
else fail "Server has $count tools, expected $want ($tools)" "Tab 1: Ctrl+C, then ./run-server.sh"; fi

if [ -f server/db/airline.db ] && n="$(uv run python -c 'from server import db
with db.connect() as c: print(c.execute("SELECT COUNT(*) FROM bookings").fetchone()[0])' 2>/dev/null)" && [ "$n" = 60 ]; then
  ok "Database seeded (60 bookings)"
else fail "Database missing or damaged" "./reset.sh"; fi

echo
if [ "$problems" = 0 ]; then ok "All good."; else bad "$problems problem(s). Fix the first one, then run ./check.sh again."; exit 1; fi
