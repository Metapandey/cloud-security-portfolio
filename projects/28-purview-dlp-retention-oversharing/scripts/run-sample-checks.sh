#!/usr/bin/env bash
# Run every check on the synthetic sample data. The configuration check exits 0 even with failures, because
# the sample tenant has deliberate weaknesses and the score is the output. The test cases exit 1 only when a
# case fails, and a known gap is not a failure.
# Run it from the project folder: ./scripts/run-sample-checks.sh
set -uo pipefail
cd "$(dirname "$0")/.."
STD=config/dlp-standard.json
AS_OF=2026-12-14

echo "== validate_dlp.py"
python3 scripts/validate_dlp.py "$STD"
echo
echo "== check_dlp.py"
python3 scripts/check_dlp.py "$STD" data/dlp-export.sample.json --exceptions data/exception-register.sample.csv --as-of "$AS_OF"
echo
echo "== dlp_tests.py"
python3 scripts/dlp_tests.py "$STD" data/dlp-test-cases.sample.json
echo "(exit code $?)"
echo
echo "== oversharing_report.py"
python3 scripts/oversharing_report.py "$STD" data/sharing-inventory.sample.csv --top 10
