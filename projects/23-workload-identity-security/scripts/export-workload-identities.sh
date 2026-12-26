#!/usr/bin/env bash
# Read-only export of app registrations, sign-in activity and federated credentials through az rest.
# Usage: ./scripts/export-workload-identities.sh OUT_DIR
# Then:  python3 scripts/normalise_export.py OUT_DIR OUT_DIR/apps.json
# Needs a signed-in identity with Application.Read.All and AuditLog.Read.All (or the Reports Reader
# and Application Administrator roles). It sends GET requests only and changes nothing.
set -euo pipefail

out="${1:?usage: export-workload-identities.sh OUT_DIR}"
mkdir -p "$out"
graph="https://graph.microsoft.com"

command -v az >/dev/null || { echo "az CLI not found" >&2; exit 1; }

get_all() { # get_all URL FILE : follows @odata.nextLink, so a large tenant is exported in full
  local url="$1" page
  echo '{"value": []}' > "$2"
  while [[ -n "$url" ]]; do
    page=$(az rest --method get --url "$url" --output json)
    url=$(printf '%s' "$page" | python3 -c '
import json, sys
page, target = json.load(sys.stdin), sys.argv[1]
rows = json.load(open(target, encoding="utf-8"))["value"] + page["value"]
json.dump({"value": rows}, open(target, "w", encoding="utf-8"))
sys.stdout.write(page.get("@odata.nextLink", ""))' "$2")
  done
}

echo "applications"
get_all "$graph/v1.0/applications?\$select=id,appId,displayName,signInAudience,createdDateTime,tags,passwordCredentials,keyCredentials,requiredResourceAccess&\$expand=owners(\$select=id,userPrincipalName,accountEnabled)&\$top=100" "$out/applications.json"

echo "sign-in activity (beta)"
get_all "$graph/beta/reports/servicePrincipalSignInActivities?\$top=500" "$out/signin-activity.json"

echo "Microsoft Graph app roles"
az rest --method get --url "$graph/v1.0/servicePrincipals(appId='00000003-0000-0000-c000-000000000000')?\$select=appRoles" \
  --query "{value: appRoles[].{id: id, value: value}}" > "$out/graph-app-roles.json"

echo "federated credentials"
python3 - "$out" <<'PY' > "$out/federated.json"
import json, subprocess, sys
out = sys.argv[1]
apps = json.load(open(f"{out}/applications.json"))["value"]
result = {}
for a in apps:
    url = f"https://graph.microsoft.com/v1.0/applications/{a['id']}/federatedIdentityCredentials"
    raw = subprocess.run(["az", "rest", "--method", "get", "--url", url], check=True, capture_output=True, text=True).stdout
    result[a["id"]] = json.loads(raw)
json.dump(result, sys.stdout)
PY

echo "written to $out. Next: python3 scripts/normalise_export.py $out $out/apps.json"
