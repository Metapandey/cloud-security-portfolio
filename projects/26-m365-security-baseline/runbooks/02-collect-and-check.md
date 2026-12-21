# 2. Collect and check

Goal: get the first honest score, with no change to the tenant.

1. Run the collector in a lab first. It only reads.

   ```powershell
   ./scripts/export-settings.ps1 -TenantName contoso -AuditRetentionDays 180 -SignInLogsToWorkspace -OutFile m365-settings.json
   ```

   Pass `-AuditRetentionDays` and `-SignInLogsToWorkspace` only if you have confirmed them. Anything not passed is left out and reported as NOT CHECKED.
2. Compare the file with `data/m365-settings.sample.json`. Fix any property name that differs in the collector.
3. Copy `data/exception-register.sample.csv` to your own register and empty it, keeping the header.
4. Run the check.

   ```bash
   python3 scripts/check_baseline.py config/baseline-standard.json m365-settings.json --exceptions exception-register.csv --markdown report.md
   ```

5. Open each FAIL in the admin centre and confirm the evidence line. If the collector is wrong, fix the collector, not the status.
6. Run `queries/Q-06-legacy-protocol-use.kql` and `queries/Q-01-forwarding-rules.kql` now. They show who would be affected by EXO-01, EXO-02 and EXO-08 before you touch them.

Done when every FAIL has been confirmed in the portal and the NOT CHECKED list is short and explained.
