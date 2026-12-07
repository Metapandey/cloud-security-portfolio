#!/usr/bin/env bash
# Run every checker on the synthetic sample data. Each one exits 1 because the samples hold
# deliberate problems, so this script prints the results and does not stop on that.
# Run it from the project folder: ./scripts/run-sample-checks.sh
set -uo pipefail
cd "$(dirname "$0")/.."
T=2026-11-25
A="data/entra-assignments.sample.json data/azure-assignments.sample.json"

echo "== pim_audit.py"
python3 scripts/pim_audit.py config/catalog.json data/admin-accounts.sample.json data/role-settings.sample.json \
  data/access-reviews.sample.json --assignments $A --today $T
echo
echo "== activation_review.py"
python3 scripts/activation_review.py config/catalog.json data/activations.sample.json --assignments $A --today $T
echo
echo "== conversion_plan.py"
python3 scripts/conversion_plan.py config/catalog.json data/admin-accounts.sample.json data/role-settings.sample.json \
  --assignments $A --today $T
echo
echo "== render_pim_rules.py and deploy-pim-rules.sh (dry run)"
out=$(mktemp -d)
python3 scripts/render_pim_rules.py config/catalog.json config/params.example.json --out "$out/build" --today 2026-12-01 | sed "s#$out/build#build#"
./scripts/deploy-pim-rules.sh "$out/build" | head -n 12
rm -rf "$out"
