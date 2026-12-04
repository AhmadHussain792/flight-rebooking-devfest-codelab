#!/usr/bin/env bash
# One-time setup in Cloud Shell. Safe to run again.
source "$(dirname "$0")/scripts/lib.sh"
failed=0

step "1/5  Google Cloud project and billing"
info "If Cloud Shell asks you to authorize gcloud, click Authorize."
# gcloud config is what step 0 sets and what check.sh compares against; the env var is a fallback.
PROJECT="$(gcloud config get-value project 2>/dev/null)"
[ "$PROJECT" = "(unset)" ] && PROJECT=""
PROJECT="${PROJECT:-$GOOGLE_CLOUD_PROJECT}"
mapfile -t MY_PROJECTS < <(timeout 20 gcloud projects list --format='value(projectId)' 2>/dev/null)
if [ -z "$PROJECT" ] && [ "${#MY_PROJECTS[@]}" = 1 ]; then
  PROJECT="${MY_PROJECTS[0]}"
  info "No project was selected; using your only project, $PROJECT."
fi
show_projects() {
  if [ "${#MY_PROJECTS[@]}" = 0 ]; then
    info "You have no projects yet. Make one (step 0 on the attendee page): https://console.cloud.google.com/projectcreate"
  else
    info "Your project IDs:"; printf '     %s\n' "${MY_PROJECTS[@]}"
  fi
  info "Then run: gcloud config set project YOUR_PROJECT_ID   (and ./setup.sh again)"
}
if [ -z "$PROJECT" ]; then
  bad "No project selected."; show_projects; exit 1
fi
if ! timeout 20 gcloud projects describe "$PROJECT" --format='value(projectId)' >/dev/null 2>&1; then
  bad "Can't open project '$PROJECT'. Use the project ID (not its name), with the account that created it."
  show_projects; exit 1
fi
gcloud config set project "$PROJECT" >/dev/null 2>&1
ok "Project: $PROJECT"
billing="$(timeout 15 gcloud billing projects describe "$PROJECT" --format='value(billingEnabled)' 2>/dev/null)"
case "$billing" in
  True) ok "Billing is on" ;;
  False)
    bad "Billing is not linked to $PROJECT."
    info "Link your event credits: https://console.cloud.google.com/billing/linkedaccount?project=$PROJECT"
    info "(Link a billing account -> pick the trial billing account -> Set account), then run ./setup.sh again."
    failed=1 ;;
  *) info "(Could not read billing; carrying on.)" ;;
esac

step "2/5  Turning on Agent Platform, Cloud Trace, Logging and Telemetry (about a minute the first time)"
if [ "$billing" = False ]; then
  bad "Skipped: Google Cloud needs billing before it can turn these on."
elif gcloud services enable aiplatform.googleapis.com cloudtrace.googleapis.com logging.googleapis.com \
     telemetry.googleapis.com --project "$PROJECT" >/tmp/lra-apis.log 2>&1; then
  ok "APIs are on"
else
  bad "Could not turn on the APIs."; info "$(tail -2 /tmp/lra-apis.log)"
  info "Most often: billing is not linked yet: https://console.cloud.google.com/billing/linkedaccount?project=$PROJECT"
  info "Link your event credits there, then run ./setup.sh again."
  failed=1
fi

step "3/5  Installing Python packages"
if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh >/tmp/lra-uv.log 2>&1
fi
if command -v uv >/dev/null 2>&1 && uv sync --frozen >/tmp/lra-sync.log 2>&1; then
  ok "Packages installed ($(uv run python -c 'import google.adk, mcp; print("ADK", google.adk.__version__)'))"
else
  bad "Package install failed."; info "$(tail -3 /tmp/lra-sync.log 2>/dev/null)"
  exit 1
fi

step "4/5  Airline database"
if uv run python -m server.db >/dev/null; then ok "Seeded server/db/airline.db (60 passengers, 3 cancelled flights)"
else bad "Could not create the database."; failed=1; fi

step "5/5  Settings file (.env) and models"
LOCATION="$(env_get GOOGLE_CLOUD_LOCATION)"; LOCATION="${LOCATION:-global}"
export GOOGLE_CLOUD_PROJECT="$PROJECT" GOOGLE_CLOUD_LOCATION="$LOCATION" GOOGLE_GENAI_USE_ENTERPRISE=TRUE GOOGLE_GENAI_USE_VERTEXAI=TRUE
export SMALL_MODEL="$(env_get SMALL_MODEL)" STRONG_MODEL="$(env_get STRONG_MODEL)"
if picked="$(uv run python -m tools.models pick 2>/tmp/lra-models.log)"; then
  eval "$picked"
  ok "Models: $SMALL_MODEL (small) and $STRONG_MODEL (strong)"
else
  bad "No Gemini model answered in $PROJECT."; info "$(tail -3 /tmp/lra-models.log)"
  info "Check billing and that the APIs are on, then run ./setup.sh again."
  SMALL_MODEL="${SMALL_MODEL:-gemini-3.5-flash-lite}"; STRONG_MODEL="${STRONG_MODEL:-gemini-3.5-flash}"
  failed=1
fi
cat > .env <<EOF
# Written by ./setup.sh. Re-run it to refresh.
GOOGLE_CLOUD_PROJECT=$PROJECT
GOOGLE_CLOUD_LOCATION=$LOCATION
GOOGLE_GENAI_USE_ENTERPRISE=TRUE
GOOGLE_GENAI_USE_VERTEXAI=TRUE
SMALL_MODEL=$SMALL_MODEL
STRONG_MODEL=$STRONG_MODEL
MCP_URL=http://localhost:8080/mcp
EOF
ok "Wrote .env"

echo
if [ "$failed" = 0 ]; then ok "Setup done. Next: ./run-server.sh in this tab."
else bad "Setup finished with problems (see ❌ above). Ask a floor helper, or run ./check.sh."; exit 1; fi
