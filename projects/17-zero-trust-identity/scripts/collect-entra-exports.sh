#!/usr/bin/env bash
# Read-only export of the Entra ID data the project 17 checkers need.
# Usage: ./collect-entra-exports.sh [OUT_DIR] [DAYS_OF_SIGNINS]
#
# Needs: az CLI signed in as a reader (Global Reader plus Security Reader is enough), python3.
# It only sends GET requests to Microsoft Graph. Nothing is changed in the tenant.
# Sign-in logs need Entra ID P1. Report-only results are inside those logs.
set -euo pipefail

OUT="${1:-./exports}"
DAYS="${2:-14}"
GRAPH="https://graph.microsoft.com/v1.0"
HERE="$(cd "$(dirname "$0")" && pwd)"
RAW="$OUT/raw"
mkdir -p "$RAW"

get() { # get URL FILE : writes every row, following @odata.nextLink. A single object is written as it is.
  local url="$1" page
  echo '[]' > "$2"
  while [[ -n "$url" ]]; do
    page=$(az rest --method get --url "$url" --headers "ConsistencyLevel=eventual" --output json)
    url=$(printf '%s' "$page" | python3 -c '
import json, sys
page, target = json.load(sys.stdin), sys.argv[1]
rows = json.load(open(target, encoding="utf-8")) + page["value"] if "value" in page else page
json.dump(rows, open(target, "w", encoding="utf-8"))
sys.stdout.write(page.get("@odata.nextLink", ""))' "$2")
  done
}

echo "Conditional Access policies"
get "$GRAPH/identity/conditionalAccess/policies" "$RAW/ca-policies.json"

echo "Role assignments, active and eligible"
get "$GRAPH/roleManagement/directory/roleAssignmentScheduleInstances?\$expand=principal,roleDefinition" "$RAW/roles-active.json"
get "$GRAPH/roleManagement/directory/roleEligibilityScheduleInstances?\$expand=principal,roleDefinition" "$RAW/roles-eligible.json"

echo "Applications with owners and credentials"
get "$GRAPH/applications?\$select=displayName,appId,passwordCredentials,keyCredentials,requiredResourceAccess&\$expand=owners(\$select=id)&\$top=999" "$RAW/applications.json"
get "$GRAPH/servicePrincipals(appId='00000003-0000-0000-c000-000000000000')?\$select=appRoles" "$RAW/graph-approles.json"

SINCE="$(date -u -d "-${DAYS} days" +%Y-%m-%dT00:00:00Z)"
echo "Sign-ins since $SINCE (this can take a while)"
# authenticationDetails, which shows the MFA method used, is only in the beta version of this endpoint.
get "${GRAPH/v1.0/beta}/auditLogs/signIns?\$filter=createdDateTime ge $SINCE&\$top=999" "$RAW/signins.json" || echo "Sign-in export failed. Check the P1 licence and the AuditLog.Read.All permission."

python3 "$HERE/normalise_exports.py" "$RAW" "$OUT"
echo "Done. Files in $OUT"
