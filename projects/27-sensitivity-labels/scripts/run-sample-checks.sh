#!/usr/bin/env bash
# Run every check on the synthetic sample data. The label check exits 0 even with failures, because the
# sample tenant has deliberate weaknesses and the score is the output. The test cases exit 1 only when a
# case fails, and a known gap is not a failure.
# Run it from the project folder: ./scripts/run-sample-checks.sh
set -uo pipefail
cd "$(dirname "$0")/.."
STD=config/label-standard.json
AS_OF=2026-12-14

echo "== validate_labels.py"
python3 scripts/validate_labels.py "$STD"
echo
echo "== check_labels.py"
python3 scripts/check_labels.py "$STD" data/labels-export.sample.json --exceptions data/exception-register.sample.csv --as-of "$AS_OF"
echo
echo "== label_tests.py"
python3 scripts/label_tests.py "$STD" data/label-test-cases.sample.json
echo "(exit code $?)"
