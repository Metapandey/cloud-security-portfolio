#!/usr/bin/env bash
# Run every checker on the synthetic sample data. The checkers exit 1 because the samples hold
# deliberate problems, so this script prints the results and does not stop on that.
# Run it from the project folder: ./scripts/run-sample-checks.sh
set -uo pipefail
cd "$(dirname "$0")/.."
STD=config/workload-standard.json
APPS=data/app-registrations.sample.json
TODAY=2026-12-14

echo "== audit_workload_identities.py"
python3 scripts/audit_workload_identities.py $STD $APPS --managed-identities data/managed-identities.sample.json --today $TODAY
echo
echo "== federation_check.py"
python3 scripts/federation_check.py $STD $APPS --today $TODAY
echo
echo "== migration_plan.py"
python3 scripts/migration_plan.py $STD $APPS --today $TODAY
echo
echo "== normalise_export.py on a raw Graph example, then the audit"
out=$(mktemp -d)
python3 scripts/normalise_export.py data/graph-raw-example "$out/apps.json" | sed "s#$out/apps.json#apps.json#"
python3 scripts/audit_workload_identities.py $STD "$out/apps.json" --today $TODAY | sed "s#$out/apps.json#apps.json#"
rm -rf "$out"
echo
echo "== apply-policy.sh (dry run and refusal)"
./scripts/apply-policy.sh policies/app-management-policy.json
# This one is refused on purpose, so its exit code is not a failure of the checks.
./scripts/apply-policy.sh policies/CA-23-01-workload-identities-trusted-locations.json || true
