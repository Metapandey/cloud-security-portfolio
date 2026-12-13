#!/usr/bin/env bash
# Run every checker on the synthetic sample data. The checkers exit 1 because the samples hold
# deliberate problems, so this script prints the results and does not stop on that.
# Run it from the project folder: ./scripts/run-sample-checks.sh
set -uo pipefail
cd "$(dirname "$0")/.."

echo "== policy_lint.py on the templates"
python3 scripts/policy_lint.py config/risk-standard.json policies
echo
echo "== policy_lint.py on a tenant export (as found)"
python3 scripts/policy_lint.py config/risk-standard.json data/ca-policies.sample.json --today 2026-12-01
echo
echo "== readiness_check.py"
python3 scripts/readiness_check.py config/risk-standard.json data/auth-methods.sample.json
echo
echo "== rollout_gate.py"
python3 scripts/rollout_gate.py config/risk-standard.json data/report-only-results.sample.json
echo
echo "== triage.py"
python3 scripts/triage.py config/risk-standard.json data/risk-events.sample.json data/context.sample.json --today 2026-12-02
echo
echo "== render_policies.py and deploy-policies.sh (dry run)"
out=$(mktemp -d)
python3 scripts/render_policies.py config/params.example.json --out "$out/build" | sed "s#$out/build#build#"
./scripts/deploy-policies.sh "$out/build" | head -n 2
./scripts/deploy-policies.sh "$out/build" --apply
rm -rf "$out"
