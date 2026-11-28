#!/usr/bin/env bash
# Stage demo 1: copy the airline data into BigQuery, so Google's managed BigQuery MCP server can query it.
source "$(dirname "$0")/../scripts/lib.sh"
PROJECT="$(gcloud config get-value project 2>/dev/null)"
DATASET="${DATASET:-lions_rock_airways}"
LOCATION="${BQ_LOCATION:-asia-east2}"
OUT="$(mktemp -d)"

gcloud services enable bigquery.googleapis.com --project "$PROJECT" >/dev/null && ok "BigQuery API on"
uv run python - "$OUT" <<'PY' || { bad "Could not export the tables"; exit 1; }
import csv, sys
from server import db
out = sys.argv[1]
with db.connect() as conn:
    for table in ["flights", "passengers", "bookings", "rebooking_requests", "hotel_vouchers"]:
        cur = conn.execute(f"SELECT * FROM {table}")
        with open(f"{out}/{table}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow([d[0] for d in cur.description])
            w.writerows(cur.fetchall())
PY
bq --project_id "$PROJECT" --location "$LOCATION" mk --dataset --force "$PROJECT:$DATASET" >/dev/null
for t in flights passengers bookings rebooking_requests hotel_vouchers; do
  bq --project_id "$PROJECT" --location "$LOCATION" load --replace --autodetect --source_format=CSV \
     --skip_leading_rows=1 "$DATASET.$t" "$OUT/$t.csv" >/dev/null && ok "Loaded $DATASET.$t" || bad "Failed: $t"
done
echo
info "In Antigravity on your laptop, add Google's managed BigQuery MCP server:"
info "  https://bigquery.googleapis.com/mcp   (signed in as a user with BigQuery access to $PROJECT)"
info "Then ask: Using BigQuery, how many Gold members were on the cancelled flights in $DATASET?"
