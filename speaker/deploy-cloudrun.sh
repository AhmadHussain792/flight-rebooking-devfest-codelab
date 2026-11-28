#!/usr/bin/env bash
# Stage demo 2: the same airline server on Cloud Run, reachable only with IAM (never public).
#   speaker/deploy-cloudrun.sh [--vouchers]
source "$(dirname "$0")/../scripts/lib.sh"
PROJECT="$(gcloud config get-value project 2>/dev/null)"
REGION="${REGION:-asia-east2}"   # Hong Kong
SERVICE=lions-rock-airways
vars="ENABLE_VOUCHERS=0"; [ "${1:-}" = "--vouchers" ] && vars="ENABLE_VOUCHERS=1"

gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com --project "$PROJECT" \
  && ok "APIs on" || { bad "Could not enable Cloud Run APIs"; exit 1; }
# IAM only: no public access flag, ever.
gcloud run deploy "$SERVICE" --source . --project "$PROJECT" --region "$REGION" \
  --no-allow-unauthenticated --port 8080 --set-env-vars "$vars" --max-instances 1 --quiet \
  || { bad "Deploy failed"; exit 1; }
URL="$(gcloud run services describe "$SERVICE" --project "$PROJECT" --region "$REGION" --format='value(status.url)')"
ok "Deployed: $URL/mcp (IAM authentication required)"
echo
info "Show that it refuses strangers:   curl -s -o /dev/null -w '%{http_code}\n' $URL/mcp   -> 403"
info "Use it with your own Google identity through a local proxy:"
info "  gcloud run services proxy $SERVICE --region $REGION --port 8081"
info "  MCP_URL=http://localhost:8081/mcp ./run-agents.sh      (or point Antigravity at that URL)"
