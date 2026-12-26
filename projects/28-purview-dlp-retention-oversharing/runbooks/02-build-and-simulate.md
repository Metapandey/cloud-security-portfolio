# 2. Build and simulate

Goal: create the policies so they log matches and block nothing, and prove the rules do what the business signed off.

1. Run the model against the standard and read the result.

   ```bash
   python3 scripts/dlp_tests.py config/dlp-standard.json data/dlp-test-cases.sample.json
   ```

2. Write the lab sheet and keep it for the lab run.

   ```bash
   python3 scripts/dlp_tests.py config/dlp-standard.json data/dlp-test-cases.sample.json --sheet templates/lab-test-sheet.md
   ```

3. Preview the commands. Nothing changes without `-Apply`.

   ```powershell
   ./scripts/publish-dlp.ps1 -Policies DLP-P1,DLP-P2,DLP-P3 -AlertAddress soc@contoso-lab.example
   ```

4. In a lab tenant, create the policies in test mode with `-Apply`. Add `-PilotGroup` to limit mail and Teams to one group.
5. Run every case in the lab sheet with a test user and a mailbox you own in another domain. Write what happened. A case that does not match is either a tenant setting to fix or a decision to take back to the working session.
6. Read the matches in the activity explorer and with query `queries/Q-01-dlp-matches-by-policy-and-day.kql`. Look for rules that match too much (a common ID format) or too little.
7. Tune the counts and confidence in the standard, run the model again and rebuild. Change the rule and the test case together.

Done when every lab case passes or has a known gap note with an owner, and two weeks of production matches in test mode were read and tuned.
