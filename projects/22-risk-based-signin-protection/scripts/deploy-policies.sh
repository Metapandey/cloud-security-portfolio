#!/usr/bin/env bash
# Create or update the CA-22 risk-based Conditional Access policies from rendered JSON files.
#
#   ./deploy-policies.sh build            dry run: lists what would be created or updated, calls nothing
#   ./deploy-policies.sh build --apply    calls Microsoft Graph through az rest
#
# Files come from render_policies.py. Enforced policies are refused unless CHANGE_RECORD is set,
# for example CHANGE_RECORD=CHG-0042. A build made from the example IDs is refused with --apply.
# Needs `az login` with Policy.ReadWrite.ConditionalAccess consent for --apply and an Entra ID P2
# license for risk conditions. The dry run needs nothing but Python 3.
set -euo pipefail

dir="${1:?folder of rendered policy files}"
apply=false
[[ "${2:-}" == "--apply" ]] && apply=true
base="https://graph.microsoft.com/v1.0/identity/conditionalAccess/policies"

field() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))[sys.argv[2]])' "$1" "$2"; }

if $apply && [[ -f "$dir/_build.json" ]] && [[ "$(field "$dir/_build.json" example_ids)" == "True" ]]; then
  echo "refusing to apply: the build holds the example IDs" >&2
  exit 1
fi

existing='{}'
if $apply; then
  existing=$(az rest --method get --url "$base" --query "value[].{id:id,name:displayName}" --output json |
    python3 -c 'import json,sys; print(json.dumps({r["name"]: r["id"] for r in json.load(sys.stdin)}))')
fi

shopt -s nullglob
files=("$dir"/CA-22-*.json)
[[ ${#files[@]} -gt 0 ]] || { echo "no CA-22 policy files in $dir" >&2; exit 1; }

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
  id=$(python3 -c 'import json,sys; print(json.loads(sys.argv[1]).get(sys.argv[2], ""))' "$existing" "$name")
  if [[ -n "$id" ]]; then
    az rest --method patch --url "$base/$id" --headers "Content-Type=application/json" --body "@$f" > /dev/null
    echo "updated '$name' ($state)"
  else
    az rest --method post --url "$base" --headers "Content-Type=application/json" --body "@$f" > /dev/null
    echo "created '$name' ($state)"
  fi
done
