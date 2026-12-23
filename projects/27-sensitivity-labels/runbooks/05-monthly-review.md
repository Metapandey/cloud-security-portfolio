# 5. Monthly review

Goal: notice drift and misuse while they are small.

1. Collect and check.

   ```powershell
   ./scripts/export-label-config.ps1 -TenantName contoso -OutFile labels-export.json
   ```

   ```bash
   python3 scripts/check_labels.py config/label-standard.json labels-export.json --exceptions exception-register.csv --fail-on High --markdown report.md
   ```

2. Run the four queries in the workspace and save the output with the date.
   - `queries/Q-01-label-downgrades-and-removals.kql`: read every reason given for lowering a Highly Confidential label.
   - `queries/Q-02-label-adoption-by-day.kql`: check that the default label is not the only one in use.
   - `queries/Q-03-repeat-downgraders.kql`: ask the top few why, kindly.
   - `queries/Q-04-label-admin-changes.kql`: every change to a label or policy needs a change record.
3. Re-run the test cases after any change to the standard, and the lab sheet after any change to the tenant.
4. Review auto-labeling: policies that sit in simulation past 30 days (AUT-02), matches that people corrected by hand, and new data types that should be added.
5. Review exceptions. Remove stale rows, chase expired ones and warn owners of any that end within 30 days.
6. Use `templates/label-change-request.md` for every taxonomy change. Retire a label by unpublishing it first, relabelling content, and only then removing it.
7. Store the report. File a ticket for every control that went from PASS to FAIL.

Done when every regression has an owner and an outcome and the report is stored.
