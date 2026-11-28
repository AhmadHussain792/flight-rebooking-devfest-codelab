#!/usr/bin/env bash
# Delay a flight, for the follow-up question.   ./delay-flight.sh LR103 3h
source "$(dirname "$0")/scripts/lib.sh"
exec uv run python -m tools.delay_flight "$@"
