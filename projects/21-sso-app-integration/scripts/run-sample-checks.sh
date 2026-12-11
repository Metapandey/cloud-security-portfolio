#!/usr/bin/env bash
# Run every checker on the synthetic sample data. The audits exit 1 because the samples hold
# deliberate problems, so this script prints the results and does not stop on that.
# Run it from the project folder: ./scripts/run-sample-checks.sh
set -uo pipefail
cd "$(dirname "$0")/.."
T=2026-12-01

echo "== app_audit.py"
python3 scripts/app_audit.py config/sso-standard.json data/apps.sample.json --today $T
echo
echo "== adfs_plan.py"
python3 scripts/adfs_plan.py config/sso-standard.json data/adfs-relying-parties.sample.json --today $T
echo
echo "== scim_check.py"
python3 scripts/scim_check.py config/sso-standard.json data/scim-provisioning.sample.json
echo
echo "== b2b_audit.py"
python3 scripts/b2b_audit.py config/sso-standard.json data/cross-tenant.sample.json --today $T
echo
echo "== render_apps.py rejects a request that breaks the standard"
python3 scripts/render_apps.py config/sso-standard.json data/apps.bad-request.sample.json config/params.example.json --out "${TMPDIR:-/tmp}/p21-bad" --today $T
echo
echo "== render_apps.py and deploy-apps.sh (dry run)"
out=$(mktemp -d)
python3 scripts/render_apps.py config/sso-standard.json config/apps.example.json config/params.example.json --out "$out/build" --today $T | sed "s#$out/build#build#"
./scripts/deploy-apps.sh "$out/build" | sed "s#$out/build#build#" | sed -E 's/  <-.*//' | head -n 5
rm -rf "$out"
