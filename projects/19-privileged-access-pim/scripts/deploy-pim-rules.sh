#!/usr/bin/env bash
# Apply rendered PIM role settings to Microsoft Entra roles through Microsoft Graph.
#
#   ./deploy-pim-rules.sh build            dry run: lists every rule it would patch, calls nothing
#   ./deploy-pim-rules.sh build --apply    looks up each role policy and patches the rules
#
# Files come from render_pim_rules.py. --apply is refused for a build that still holds the example
# IDs (an EXAMPLE_IDS marker in the folder). Needs `az login` as a Privileged Role Administrator, with
# RoleManagementPolicy.ReadWrite.Directory consent. The dry run needs nothing but Python 3.
# Set PIM_SCOPE_TYPE if your tenant expects a different scopeType in the policy assignment filter.
set -euo pipefail

dir="${1:?folder of rendered role settings}"
apply=false
[[ "${2:-}" == "--apply" ]] && apply=true
scope_type="${PIM_SCOPE_TYPE:-DirectoryRole}"
base="https://graph.microsoft.com/v1.0/policies"

field() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))[sys.argv[2]])' "$1" "$2"; }

if $apply && [[ -e "$dir/EXAMPLE_IDS" ]]; then
  echo "refusing to apply: the build holds the example IDs. Put your own IDs in params.json and render again." >&2
  exit 1
fi
[[ -e "$dir/LAB" ]] && echo "note: this is a LAB build, approval was switched off for tiers without an approver group"

shopt -s nullglob
roles=("$dir"/*/role.json)
[[ ${#roles[@]} -gt 0 ]] || { echo "no rendered roles in $dir" >&2; exit 1; }

for rolefile in "${roles[@]}"; do
  folder=$(dirname "$rolefile")
  name=$(field "$rolefile" name)
  role_id=$(field "$rolefile" id)
  rules=("$folder"/*_*.json)
  if ! $apply; then
    echo "dry run: '$name' would get ${#rules[@]} rule(s):"
    for r in "${rules[@]}"; do echo "  PATCH rules/$(basename "$r" .json)"; done
    continue
  fi
  policy_id=$(az rest --method get \
    --url "$base/roleManagementPolicyAssignments?\$filter=scopeId eq '/' and scopeType eq '$scope_type' and roleDefinitionId eq '$role_id'" \
    --query "value[0].policyId" --output tsv)
  [[ -n "$policy_id" ]] || { echo "no policy found for '$name'" >&2; exit 1; }
  for r in "${rules[@]}"; do
    rule_id=$(basename "$r" .json)
    az rest --method patch --url "$base/roleManagementPolicies/$policy_id/rules/$rule_id" \
      --headers "Content-Type=application/json" --body "@$r" > /dev/null
    echo "updated '$name' $rule_id"
  done
done
$apply || echo "dry run only. Add --apply to call Microsoft Graph."
