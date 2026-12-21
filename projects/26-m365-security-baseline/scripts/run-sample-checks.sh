#!/usr/bin/env bash
# Run every check on the synthetic sample data. The baseline check exits 0 even with failures, because the
# sample tenant has deliberate weaknesses and the score is the output. compare_exports.py exits 1 when a
# control regressed, and that is expected on the sample, so the exit code is printed and ignored.
# Run it from the project folder: ./scripts/run-sample-checks.sh
set -uo pipefail
cd "$(dirname "$0")/.."
STD=config/baseline-standard.json
AS_OF=2026-12-14

echo "== validate_baseline.py"
python3 scripts/validate_baseline.py "$STD"
echo
echo "== check_baseline.py"
python3 scripts/check_baseline.py "$STD" data/m365-settings.sample.json --exceptions data/exception-register.sample.csv --as-of "$AS_OF"
echo
echo "== compare_exports.py"
python3 scripts/compare_exports.py "$STD" data/m365-settings.previous.sample.json data/m365-settings.sample.json
echo "(exit code $? is 1 because four controls regressed)"
