#!/usr/bin/env bash
# Run every check on the synthetic sample data. Run it from anywhere: ./scripts/run-sample-checks.sh
# Two sample agents are unsafe on purpose, so threat_model.py shows BLOCK and still exits 0.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
STD=config/agent-standard.json
AGENTS=data/agents.sample.json
status=0

echo "== validate_agents.py"
python3 scripts/validate_agents.py || status=1
echo
echo "== threat_model.py"
python3 scripts/threat_model.py "$STD" "$AGENTS" || status=1
echo
echo "== injection_tests.py"
python3 scripts/injection_tests.py "$STD" "$AGENTS" data/attack-cases.sample.json || status=1
exit $status
