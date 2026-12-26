# 6. Review every month

Goal: keep the protection alive after the project team has left.

1. Collect the tenant and check it.

   ```powershell
   ./scripts/export-copilot-config.ps1 -TenantName contoso -PhiGroupWebSearch Disabled -OutFile copilot-export.json
   ```

   ```bash
   python3 scripts/check_copilot.py config/copilot-hipaa-standard.json copilot-export.json --exceptions exception-register.csv --markdown report.md
   ```
2. Run the five files in `queries/` and read the results with the site owners.
3. Go through the exception register. Nothing lasts longer than 90 days.
4. Run five lab cases again, always with C-02 and C-07. Read the Microsoft change notes for Copilot and DLP.
5. Fill in `templates/monthly-review.md`.

Done when every FAIL has an owner and a date, and the report is stored with the evidence.
