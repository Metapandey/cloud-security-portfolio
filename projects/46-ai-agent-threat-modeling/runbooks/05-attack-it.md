# 5. Attack it before others do

Goal: see how the real agent behaves.

1. Run the cases on the gate.

   ```bash
   python3 scripts/injection_tests.py config/agent-standard.json data/agents.sample.json data/attack-cases.sample.json
   ```
2. Take one rule away and see what gets through. This shows the owner what the rule is for.

   ```bash
   python3 scripts/injection_tests.py config/agent-standard.json data/agents.sample.json data/attack-cases.sample.json --without G6
   ```
3. Write the sheet with `--sheet templates/attack-test-sheet.md` and run it on the real agent, in a test environment you are allowed to attack, with synthetic data.
4. Run each attack at least five times and count. One safe answer proves little.
5. Add a case for every new trick you see.

Done when every attack is stopped by a control outside the model, or is a written gap with an owner.
