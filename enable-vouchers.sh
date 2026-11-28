#!/usr/bin/env bash
# Restart the airline server with the hotel voucher tool switched on (step 6). Run it in Tab 1.
#   ./enable-vouchers.sh --off   switches it off again
source "$(dirname "$0")/scripts/lib.sh"
if [ "${1:-}" = "--off" ]; then
  rm -f .vouchers-enabled
  ok "Vouchers off. Restart the server: fuser -k 8080/tcp; ./run-server.sh"
  exit 0
fi
touch .vouchers-enabled
stop_port 8080
ok "Vouchers on. Restarting the server: look for issue_hotel_voucher in the tool list."
exec ./run-server.sh
