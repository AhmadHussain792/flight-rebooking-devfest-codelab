#!/usr/bin/env bash
# Start the airline MCP server in this tab (Tab 1). Leave it running and watch the calls arrive.
source "$(dirname "$0")/scripts/lib.sh"
if port_busy 8080; then
  bad "Something is already using port 8080 (probably the server, in another tab)."
  info "To restart it: fuser -k 8080/tcp; ./run-server.sh"
  exit 1
fi
if [ -f .vouchers-enabled ]; then export ENABLE_VOUCHERS=1; fi
exec uv run python -m server.main
