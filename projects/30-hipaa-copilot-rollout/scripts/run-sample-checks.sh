#!/usr/bin/env bash
# Run every check on the synthetic sample data. Run it from anywhere: ./scripts/run-sample-checks.sh
# The sample tenant is weak on purpose, so check_copilot.py reports failures and still exits 0.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
STD=config/copilot-hipaa-standard.json
status=0

echo "== validate_copilot.py"
python3 scripts/validate_copilot.py || status=1
echo
echo "== check_copilot.py"
python3 scripts/check_copilot.py "$STD" data/copilot-export.sample.json --exceptions data/exception-register.sample.csv --as-of 2026-12-14 || status=1
echo
echo "== copilot_tests.py"
python3 scripts/copilot_tests.py "$STD" data/copilot-test-cases.sample.json || status=1
echo
echo "== ring_gate.py"
python3 scripts/ring_gate.py "$STD" data/ring-metrics.sample.csv || status=1
exit $status
