#!/usr/bin/env bash
# Create the catalog, access packages, the group each one grants, separation of duties rules, assignment policies and Lifecycle Workflows through Microsoft Graph.
#
#   ./deploy-lifecycle.sh build            dry run: lists every call in order, calls nothing
#   ./deploy-lifecycle.sh build --apply    creates everything with `az rest`
#
# Files come from render_lifecycle.py. --apply is refused for a build that holds the example IDs
# (an EXAMPLE_IDS marker in the folder) and when a catalog with the same name already exists, so a
# second run never creates duplicates. Needs `az login` with EntitlementManagement.ReadWrite.All and
# LifecycleWorkflows.ReadWrite.All consent, and Microsoft Entra ID Governance licences in the tenant.
# The dry run needs nothing but Python 3.
# Each package grants membership of one group (package_groups in the params). Give that group access to the
# site or application. The groups must exist, and the caller must own them or be allowed to manage them.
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
pairs() { python3 -c 'import json,sys; [print(p["package"], p["incompatibleWith"]) for p in json.load(open(sys.argv[1]))]' "$1"; }
files=$(python3 -c 'import json,sys; print("\n".join(json.load(open(sys.argv[1]))["order"]))' "$dir/manifest.json")

if ! $apply; then
  while read -r f; do
    case "$f" in
      catalog.json) echo "dry run: POST $em/catalogs  <- $f ($(pyget "$dir/$f" displayName))" ;;
      */package.json) echo "dry run: POST $em/accessPackages  <- $f ($(pyget "$dir/$f" displayName))" ;;
      */resource.json) echo "dry run: POST $em/resourceRequests, then accessPackages/{id}/resourceRoleScopes  <- $f (member of group $(pyget "$dir/$f" originId))" ;;
      incompatible.json) pairs "$dir/$f" | while read -r a b; do echo "dry run: POST $em/accessPackages/{$a}/incompatibleAccessPackages/\$ref  <- $b"; done ;;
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
declare -A package_ids
post() { az rest --method post --url "$1" --headers "Content-Type=application/json" --body @"$2" --output none; }

# Add the group to the catalog once, wait until the catalog lists it, then give the package its Member role.
grant_group() {
  local group="$1" list="$tmp/resource.json" try
  local url="$em/catalogs/$catalog_id/resources?\$filter=originId eq '$group'&\$expand=scopes"
  az rest --method get --url "$url" --output json > "$list"
  if ! has_resource "$list"; then
    python3 -c 'import json,sys; print(json.dumps({"requestType": "adminAdd", "resource": {"originId": sys.argv[1], "originSystem": "AadGroup"}, "catalog": {"id": sys.argv[2]}}))' \
      "$group" "$catalog_id" > "$tmp/body.json"
    post "$em/resourceRequests" "$tmp/body.json"
    for try in 1 2 3 4 5 6; do
      sleep "${WAIT_SECONDS:-10}"
      az rest --method get --url "$url" --output json > "$list"
      has_resource "$list" && break
    done
    has_resource "$list" || { echo "group $group did not appear in the catalog, check that it exists and that you may manage it" >&2; exit 1; }
  fi
  python3 - "$list" "$group" > "$tmp/body.json" <<'PY'
import json, sys
res, group = json.load(open(sys.argv[1]))["value"][0], sys.argv[2]
scope = next(s for s in res["scopes"] if s.get("isRootScope", True))
print(json.dumps({
    "role": {"displayName": "Member", "originSystem": "AadGroup", "originId": f"Member_{group}",
             "resource": {"id": res["id"], "originId": group, "originSystem": "AadGroup"}},
    "scope": {"id": scope["id"], "originId": group, "originSystem": "AadGroup", "isRootScope": True}}))
PY
  post "$em/accessPackages/$package_id/resourceRoleScopes" "$tmp/body.json"
}
has_resource() { python3 -c 'import json,sys; v=json.load(open(sys.argv[1]))["value"]; sys.exit(0 if v and v[0].get("scopes") else 1)' "$1"; }

while read -r f; do
  case "$f" in
    catalog.json)
      catalog_id=$(az rest --method post --url "$em/catalogs" --headers "Content-Type=application/json" --body @"$dir/$f" --query id --output tsv)
      echo "created catalog $catalog_id" ;;
    */package.json)
      subst "$dir/$f" "{{catalogId}}" "$catalog_id" > "$tmp/body.json"
      package_id=$(az rest --method post --url "$em/accessPackages" --headers "Content-Type=application/json" --body @"$tmp/body.json" --query id --output tsv)
      key=$(basename "$(dirname "$f")"); package_ids[$key]="$package_id"
      echo "created access package $package_id ($f)" ;;
    */resource.json)
      grant_group "$(pyget "$dir/$f" originId)"
      echo "added its group to $package_id" ;;
    incompatible.json)
      while read -r a b; do
        [[ -n "$a" ]] || continue
        printf '{"@odata.id": "%s"}\n' "$em/accessPackages/${package_ids[$b]}" > "$tmp/body.json"
        post "$em/accessPackages/${package_ids[$a]}/incompatibleAccessPackages/\$ref" "$tmp/body.json"
        echo "blocked $a for anyone who holds $b"
      done <<< "$(pairs "$dir/$f")" ;;
    */policy.json)
      subst "$dir/$f" "{{accessPackageId}}" "$package_id" > "$tmp/body.json"
      az rest --method post --url "$em/assignmentPolicies" --headers "Content-Type=application/json" --body @"$tmp/body.json" --query id --output tsv > /dev/null
      echo "created policy for $package_id" ;;
    workflows/*)
      az rest --method post --url "$lw" --headers "Content-Type=application/json" --body @"$dir/$f" --query id --output tsv > /dev/null
      echo "created workflow $f" ;;
  esac
done <<< "$files"
