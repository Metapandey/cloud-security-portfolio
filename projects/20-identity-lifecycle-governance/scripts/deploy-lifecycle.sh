#!/usr/bin/env bash
# Create the catalog, access packages, assignment policies and Lifecycle Workflows through Microsoft Graph.
#
#   ./deploy-lifecycle.sh build            dry run: lists every call in order, calls nothing
#   ./deploy-lifecycle.sh build --apply    creates everything with `az rest`
#
# Files come from render_lifecycle.py. --apply is refused for a build that holds the example IDs
# (an EXAMPLE_IDS marker in the folder) and when a catalog with the same name already exists, so a
# second run never creates duplicates. Needs `az login` with EntitlementManagement.ReadWrite.All and
# LifecycleWorkflows.ReadWrite.All consent, and Microsoft Entra ID Governance licences in the tenant.
# The dry run needs nothing but Python 3.
# Resources (groups, sites, apps) are not added to the packages here, see runbook 01.
set -euo pipefail

dir="${1:?folder of rendered files}"
apply=false
[[ "${2:-}" == "--apply" ]] && apply=true
base="https://graph.microsoft.com/v1.0"
em="$base/identityGovernance/entitlementManagement"
lw="$base/identityGovernance/lifecycleWorkflows/workflows"

[[ -f "$dir/manifest.json" ]] || { echo "no manifest.json in $dir, run render_lifecycle.py first" >&2; exit 1; }
if $apply && [[ -e "$dir/EXAMPLE_IDS" ]]; then
  echo "refusing to apply: the build holds the example IDs. Put your own IDs in params.json and render again." >&2
  exit 1
fi
[[ -e "$dir/LAB" ]] && echo "note: this is a LAB build, $(cat "$dir/LAB")"

pyget() { python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(d[sys.argv[2]])' "$1" "$2"; }
subst() { python3 -c 'import sys; print(open(sys.argv[1]).read().replace(sys.argv[2], sys.argv[3]), end="")' "$1" "$2" "$3"; }
files=$(python3 -c 'import json,sys; print("\n".join(json.load(open(sys.argv[1]))["order"]))' "$dir/manifest.json")

if ! $apply; then
  while read -r f; do
    case "$f" in
      catalog.json) echo "dry run: POST $em/catalogs  <- $f ($(pyget "$dir/$f" displayName))" ;;
      */package.json) echo "dry run: POST $em/accessPackages  <- $f ($(pyget "$dir/$f" displayName))" ;;
      */policy.json) echo "dry run: POST $em/assignmentPolicies  <- $f" ;;
      workflows/*) echo "dry run: POST $lw  <- $f ($(pyget "$dir/$f" displayName))" ;;
    esac
  done <<< "$files"
  exit 0
fi

name=$(pyget "$dir/catalog.json" displayName)
existing=$(az rest --method get --url "$em/catalogs?\$filter=displayName eq '$name'" --query "value[].id" --output tsv)
[[ -z "$existing" ]] || { echo "refusing to apply: a catalog named '$name' already exists ($existing)" >&2; exit 1; }

tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
catalog_id=""; package_id=""
while read -r f; do
  case "$f" in
    catalog.json)
      catalog_id=$(az rest --method post --url "$em/catalogs" --headers "Content-Type=application/json" --body @"$dir/$f" --query id --output tsv)
      echo "created catalog $catalog_id" ;;
    */package.json)
      subst "$dir/$f" "{{catalogId}}" "$catalog_id" > "$tmp/body.json"
      package_id=$(az rest --method post --url "$em/accessPackages" --headers "Content-Type=application/json" --body @"$tmp/body.json" --query id --output tsv)
      echo "created access package $package_id ($f)" ;;
    */policy.json)
      subst "$dir/$f" "{{accessPackageId}}" "$package_id" > "$tmp/body.json"
      az rest --method post --url "$em/assignmentPolicies" --headers "Content-Type=application/json" --body @"$tmp/body.json" --query id --output tsv > /dev/null
      echo "created policy for $package_id" ;;
    workflows/*)
      az rest --method post --url "$lw" --headers "Content-Type=application/json" --body @"$dir/$f" --query id --output tsv > /dev/null
      echo "created workflow $f" ;;
  esac
done <<< "$files"
