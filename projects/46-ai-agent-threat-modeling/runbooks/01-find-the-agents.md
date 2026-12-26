# 1. Find the agents

Goal: know every agent, its owner and what it can touch.

1. Run `queries/Q-01-agents-with-no-owner-or-shared-credentials.kql` and `queries/Q-04-tool-servers-per-agent.kql`. Add agents that run in code, because no portal lists them all.
2. Give each agent an owner. An agent nobody wants to own gets switched off, not adopted by IT.
3. Fill in `templates/agent-intake.md` with the owner. Thirty minutes per agent is enough.
4. Turn each form into an entry like the ones in `data/agents.sample.json`.

Done when every agent has an owner and an entry in the list.
