#!/usr/bin/env bash
# Dry run by default. Sends one policy file to Microsoft Graph through az rest.
#   Usage: ./scripts/apply-policy.sh FILE [--apply]
#   CA-*.json                 creates a Conditional Access policy (POST), keep it in report-only first
#   app-management-policy.json updates the tenant default app management policy (PATCH)
# Refuses a file that still holds {{placeholders}} or example all-zero IDs, and refuses to
# send a Conditional Access policy that is not in report-only unless CHANGE_RECORD is set.
set -euo pipefail

file="${1:?usage: apply-policy.sh FILE [--apply]}"
apply="${2:-}"
[ -f "$file" ] || { echo "no such file: $file" >&2; exit 1; }
name="$(basename "$file")"

if grep -q '{{' "$file"; then
  echo "refusing: $name still holds {{placeholders}}. Fill them in a copy first." >&2
  exit 1
fi
if grep -Eq '"?0{8}-0{4}-0{4}-0{4}-[0-9a-f]{12}"?' "$file"; then
  echo "refusing: $name holds example all-zero IDs." >&2
  exit 1
fi

case "$name" in
  CA-*)
    method=post
    url="https://graph.microsoft.com/v1.0/identity/conditionalAccess/policies"
    state="$(python3 -c "import json,sys; print(json.load(open(sys.argv[1]))['state'])" "$file")"
    if [ "$state" != "enabledForReportingButNotEnforced" ] && [ -z "${CHANGE_RECORD:-}" ]; then
      echo "refusing: state is $state and CHANGE_RECORD is not set" >&2
      exit 1
    fi
    ;;
  app-management-policy*)
    method=patch
    url="https://graph.microsoft.com/v1.0/policies/defaultAppManagementPolicy"
    ;;
  *)
    echo "unknown policy file: $name" >&2
    exit 1
    ;;
esac

if [ "$apply" != "--apply" ]; then
  echo "dry run: would $method $name to $url"
  exit 0
fi
az rest --method "$method" --url "$url" --headers "Content-Type=application/json" --body "@$file" --output none
echo "sent $name"
