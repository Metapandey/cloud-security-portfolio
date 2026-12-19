#!/usr/bin/env bash
# Run every check on the synthetic sample data. The assessment exits 0 even with gaps, because
# the sample tenant has deliberate weaknesses and the score is the output, not a pass or fail.
# Run it from the project folder: ./scripts/run-sample-checks.sh
set -uo pipefail
cd "$(dirname "$0")/.."
STD=config/assessment-standard.json
out=$(mktemp -d)

echo "== check_assessment.py"
python3 scripts/check_assessment.py $STD --export data/tenant-export.sample.json --expected data/expected-findings.json
echo
echo "== assess.py"
python3 scripts/assess.py $STD data/tenant-export.sample.json --json "$out/findings.json"
echo
echo "== plan_remediation.py"
python3 scripts/plan_remediation.py $STD "$out/findings.json"
rm -rf "$out"
