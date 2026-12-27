#!/usr/bin/env bash
# Run every check on the synthetic sample data. Run it from anywhere: ./scripts/run-sample-checks.sh
# The sample tenant is overshared on purpose, so the tools report problems and the script still exits 0 for them.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
STD=config/oversharing-standard.json
INV=data/site-inventory.sample.csv
PRB=data/probe-cases.sample.json
status=0

echo "== validate_oversharing.py"
python3 scripts/validate_oversharing.py || status=1
echo
echo "== assess_exposure.py, state now"
python3 scripts/assess_exposure.py "$STD" "$INV" --probes "$PRB" || status=1
echo
echo "== probe_runner.py"
python3 scripts/probe_runner.py "$STD" "$INV" "$PRB" || status=1
echo
echo "== cleanup_plan.py"
python3 scripts/cleanup_plan.py "$STD" "$INV" || status=1
echo
echo "== assess_exposure.py, state after"
python3 scripts/assess_exposure.py "$STD" "$INV" --state after --probes "$PRB" --top 3 || status=1
exit $status
