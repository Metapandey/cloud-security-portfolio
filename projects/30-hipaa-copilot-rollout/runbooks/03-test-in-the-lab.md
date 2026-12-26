# 3. Test in the lab

Goal: see what the tenant really does, case by case.

1. Run the model first, so you know what to expect.

   ```bash
   python3 scripts/copilot_tests.py config/copilot-hipaa-standard.json data/copilot-test-cases.sample.json
   ```
2. Write the sheet.

   ```bash
   python3 scripts/copilot_tests.py config/copilot-hipaa-standard.json data/copilot-test-cases.sample.json --sheet templates/lab-test-sheet.md
   ```
3. Turn the rules on in the lab and wait four hours.
4. Run every case by hand with a test user and synthetic files. Write what happened, also when it matches.
5. A case that does not match is a setting to fix or a decision to take back to the privacy officer. Never edit the expected result to make a case pass.

Done when every case has a result, and each known gap has an owner and a written workaround.
