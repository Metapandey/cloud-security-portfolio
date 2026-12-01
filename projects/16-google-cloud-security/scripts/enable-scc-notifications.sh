#!/usr/bin/env bash
# Stream high and critical Security Command Center findings to a Pub/Sub topic.
# SCC is an organisation level service, so this needs organisation access and is
# kept out of Terraform on purpose: a lab project cannot create it.
#
# Usage: ./enable-scc-notifications.sh ORGANIZATION_ID PROJECT_ID [DRY_RUN]
# Set DRY_RUN to anything other than "no" (the default is "yes") to print the commands only.
set -euo pipefail

if [ "$#" -lt 2 ]; then
  echo "Usage: $0 ORGANIZATION_ID PROJECT_ID [DRY_RUN]" >&2
  exit 2
fi

org="$1"
project="$2"
dry="${3:-yes}"
topic="scc-findings"
config="scc-high-critical"
filter='state="ACTIVE" AND (severity="HIGH" OR severity="CRITICAL")'

run() {
  if [ "$dry" = "no" ]; then
    "$@"
  else
    printf 'DRY RUN: %s\n' "$*"
  fi
}

run gcloud pubsub topics create "$topic" --project "$project"
run gcloud scc notifications create "$config" \
  --organization "$org" \
  --description "High and critical findings for the security team" \
  --pubsub-topic "projects/${project}/topics/${topic}" \
  --filter "$filter"
