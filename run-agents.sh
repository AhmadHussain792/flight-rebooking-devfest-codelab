#!/usr/bin/env bash
# Start the agents' web chat (adk web) on port 8000. Open it with Web Preview -> port 8000.
#   ./run-agents.sh           chat only
#   ./run-agents.sh --trace   also send traces to Cloud Trace (adk web --otel_to_cloud)
source "$(dirname "$0")/scripts/lib.sh"
extra=()
case "${1:-}" in
  "") ;;
  --trace) extra+=(--otel_to_cloud) ;;
  *) bad "Unknown option $1. Use ./run-agents.sh or ./run-agents.sh --trace"; exit 2 ;;
esac
[ -f .env ] || { bad "No .env yet. Run ./setup.sh first."; exit 1; }
if [ "$(uv run python -m tools.server_status)" = "down" ]; then
  bad "The airline server is not running. In Tab 1: ./run-server.sh"
  exit 1
fi
stop_port 8000
mkdir -p .adk
ok "Starting the chat${extra:+ with tracing}. Open Web Preview on port 8000. Stop with Ctrl+C."
# Chats are saved to .adk/sessions.db so tools/cost_report.py can read them afterwards.
# stdin from /dev/null: adk web would otherwise stop to ask a telemetry question.
exec uv run adk web --port 8000 --session_service_uri "sqlite:///.adk/sessions.db" "${extra[@]}" apps </dev/null
