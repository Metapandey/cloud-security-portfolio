#!/usr/bin/env bash
# Run every check on the synthetic sample data. The detector exits 1 because the samples hold
# deliberate attacks, so this script prints the results and does not stop on that.
# Run it from the project folder: ./scripts/run-sample-checks.sh
set -uo pipefail
cd "$(dirname "$0")/.."
STD=config/detection-standard.json
out=$(mktemp -d)

echo "== check_detections.py"
python3 scripts/check_detections.py $STD
echo
echo "== detect_local.py"
python3 scripts/detect_local.py $STD data/signins.sample.json data/events.sample.json --now 2026-12-16T00:00:00Z --json "$out/alerts.json" | sed "s#$out/alerts.json#alerts.json#"
echo
echo "== respond_plan.py with no approvals"
python3 scripts/respond_plan.py $STD "$out/alerts.json" --now 2026-12-16T10:00:00Z | tail -n 4
echo
echo "== respond_plan.py with the sample approvals"
python3 scripts/respond_plan.py $STD "$out/alerts.json" --approvals data/approvals.sample.json --now 2026-12-16T10:00:00Z
rm -rf "$out"
