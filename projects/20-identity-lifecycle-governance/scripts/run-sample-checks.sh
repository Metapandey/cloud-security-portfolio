#!/usr/bin/env bash
# Run every checker on the synthetic sample data. The audit and the plan exit 1 because the samples
# hold deliberate problems, so this script prints the results and does not stop on that.
# Run it from the project folder: ./scripts/run-sample-checks.sh
set -uo pipefail
cd "$(dirname "$0")/.."
T=2026-12-01

echo "== lifecycle_audit.py"
python3 scripts/lifecycle_audit.py config/lifecycle-standard.json data/users.sample.json \
  data/assignments.sample.json data/access-reviews.sample.json --today $T
echo
echo "== jml_plan.py"
python3 scripts/jml_plan.py config/lifecycle-standard.json data/hr-feed.sample.csv data/users.sample.json \
  data/assignments.sample.json --today $T
echo
echo "== render_lifecycle.py and deploy-lifecycle.sh (dry run)"
out=$(mktemp -d)
python3 scripts/render_lifecycle.py config/lifecycle-standard.json config/params.example.json --out "$out/build" --today $T | sed "s#$out/build#build#"
./scripts/deploy-lifecycle.sh "$out/build" | sed "s#$out/build#build#" | head -n 14
rm -rf "$out"
