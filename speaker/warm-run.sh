#!/usr/bin/env bash
# Run the whole team once, about an hour before the session, so Cloud Trace has traces to show.
# Approves every rebooking automatically. Prints the cost report at the end.
source "$(dirname "$0")/../scripts/lib.sh"
[ -f .env ] || { bad "Run ./setup.sh first."; exit 1; }
started=""
if [ "$(uv run python -m tools.server_status)" = "down" ]; then
  [ -f .vouchers-enabled ] && export ENABLE_VOUCHERS=1
  uv run python -m server.main > /tmp/lra-warm-server.log 2>&1 &
  started=$!
  sleep 4
fi
./reset.sh
uv run python speaker/warm_run.py "${1:-Signal 8 is up. Handle all cancelled evening departures.}"
status=$?
uv run tools/cost_report.py
[ -n "$started" ] && kill "$started"
exit $status
