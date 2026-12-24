#!/usr/bin/env bash
# Create or update the CA-18 Conditional Access policies from a folder of rendered JSON files.
#
#   ./deploy-policies.sh build            dry run: lists what would be created or updated, calls nothing
#   ./deploy-policies.sh build --apply    calls Microsoft Graph through az rest
#
# Files come from render_policies.py. Enforced policies are refused unless CHANGE_RECORD is set,
# for example CHANGE_RECORD=CHG-0042. So is turning an enforced policy back to report-only, which
# would drop protection without a record. Needs `az login` with Policy.ReadWrite.ConditionalAccess
# consent for --apply. The dry run needs nothing but Python 3.
set -euo pipefail

dir="${1:?folder of rendered policy files}"
apply=false
[[ "${2:-}" == "--apply" ]] && apply=true
base="https://graph.microsoft.com/v1.0/identity/conditionalAccess/policies"

field() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))[sys.argv[2]])' "$1" "$2"; }

existing='{}'
if $apply; then
  existing=$(az rest --method get --url "$base" --query "value[].{id:id,name:displayName,state:state}" --output json |
    python3 -c 'import json,sys; print(json.dumps({r["name"]: r for r in json.load(sys.stdin)}))')
fi

shopt -s nullglob
files=("$dir"/CA-18-*.json)
[[ ${#files[@]} -gt 0 ]] || { echo "no CA-18 policy files in $dir" >&2; exit 1; }

for f in "${files[@]}"; do
  name=$(field "$f" displayName)
  state=$(field "$f" state)
  if [[ "$state" == "enabled" && -z "${CHANGE_RECORD:-}" ]]; then
    echo "refusing $name: state is enabled and CHANGE_RECORD is not set" >&2
    exit 1
  fi
  if ! $apply; then
    echo "dry run: would create or update '$name' ($state)"
    continue
  fi
  live() { python3 -c 'import json,sys; print(json.loads(sys.argv[1]).get(sys.argv[2], {}).get(sys.argv[3], ""))' "$existing" "$name" "$1"; }
  id=$(live id)
  if [[ "$(live state)" == "enabled" && "$state" != "enabled" && -z "${CHANGE_RECORD:-}" ]]; then
    echo "refusing $name: it is enforced in the tenant and this file would set it to $state. Set CHANGE_RECORD to roll back" >&2
    exit 1
  fi
  if [[ -n "$id" ]]; then
    az rest --method patch --url "$base/$id" --headers "Content-Type=application/json" --body "@$f" > /dev/null
    echo "updated '$name' ($state)"
  else
    az rest --method post --url "$base" --headers "Content-Type=application/json" --body "@$f" > /dev/null
    echo "created '$name' ($state)"
  fi
done
