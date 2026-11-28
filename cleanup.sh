#!/usr/bin/env bash
# Stop the server and the chat, and explain how to delete the project.
source "$(dirname "$0")/scripts/lib.sh"
stop_port 8080 && ok "Airline server stopped"
stop_port 8000 && ok "Web chat stopped"
rm -f .vouchers-enabled
PROJECT="$(env_get GOOGLE_CLOUD_PROJECT)"
echo
info "Nothing is left running. Cloud Shell itself costs nothing."
info "When you no longer need the project, delete it so nothing can use your credits:"
info "  https://console.cloud.google.com/iam-admin/settings?project=${PROJECT:-YOUR_PROJECT}  ->  Shut down"
info "  or: gcloud projects delete ${PROJECT:-YOUR_PROJECT}"
