# 2. Model the threats

Goal: turn the list into a ranked set of risks and one decision per agent.

1. Run the model.

   ```bash
   python3 scripts/threat_model.py config/agent-standard.json agents.json
   ```
2. Start with the leak path column. An agent marked open is the first thing to fix.
3. Write one document per agent.

   ```bash
   python3 scripts/threat_model.py config/agent-standard.json agents.json --markdown threat-models
   ```
4. Sit down with the owner for an hour. Ask of each threat: could this happen here, and what would it cost? Change the weights in the standard if the group disagrees, and write down why.

Done when every agent has a decision, and each BLOCK has an owner and a date.
