# 4. Test what Copilot should and should not surface

Goal: proof, with a real test user, that Copilot answers from what it should and stays away from what it should not.

1. Run the model, so you know what to expect.

   ```bash
   python3 scripts/probe_runner.py config/oversharing-standard.json data/site-inventory.sample.csv data/probe-cases.sample.json
   ```
2. Write the lab sheet.

   ```bash
   python3 scripts/probe_runner.py config/oversharing-standard.json data/site-inventory.sample.csv data/probe-cases.sample.json --sheet templates/lab-test-sheet.md
   ```
3. Replace the sample probes with your own: one for each Critical and High site, one for each kind of test user (an intern, a guest, a department member), and a few that should work, so you see what the cleanup costs.
4. Create synthetic files in a lab site that copy the permissions and labels of the real ones. Never use a real document as a test file.
5. Run every probe by hand with the test user, in Copilot Chat and in the apps. Write what happened, also when it matches.
6. Run the probes three times: before the cleanup, after the hide and after the fixes. Wait for search to catch up between runs.
7. A probe that does not match is a setting to fix or a decision for the privacy owner. Never edit the intent to make a probe pass.

Done when every probe has a result in all three states, and each known gap has an owner and a written workaround.
