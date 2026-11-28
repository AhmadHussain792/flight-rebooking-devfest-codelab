#!/usr/bin/env bash
# Point the Antigravity CLI (agy) at the airline server. Backs up any existing settings first.
source "$(dirname "$0")/scripts/lib.sh"
uv run python -m tools.connect_antigravity || exit 1
if [ "$(uv run python -m tools.server_status)" = "down" ]; then
  bad "The airline server is not running. In Tab 1: ./run-server.sh"
  exit 1
fi
ok "Now start Antigravity: agy"
