#!/usr/bin/env bash
# Put the airline data back to Friday 17:40: every rebooking, voucher and delay is undone. Never touches .env.
source "$(dirname "$0")/scripts/lib.sh"
if uv run python -m server.db >/dev/null; then ok "Airline data reset to the start of the story."
else bad "Reset failed. Run ./setup.sh"; exit 1; fi
