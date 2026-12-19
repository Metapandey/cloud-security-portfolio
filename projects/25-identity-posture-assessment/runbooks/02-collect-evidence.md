# 2. Collect evidence

Goal: produce one export of the tenant and the supporting query results, on a known date, that every finding can point to.

1. Run the collector. In a lab, compare the output with `data/tenant-export.sample.json` first, because Graph property names change.

   ```powershell
   ./scripts/collect-export.ps1 -BreakGlassUpn breakglass01@contoso.example,breakglass02@contoso.example `
       -BreakGlassAlertExists -DomainRestrictionMode allowlist -OutFile tenant-export.json
   ```

2. Open the file and check each section has rows: users, policies, assignments, PIM settings, reviews and external collaboration. An empty section means the access was too narrow or the licence is missing (sign-in activity and Identity Protection need Entra ID P1 or P2). The assessment marks a missing section as NOT ASSESSED, never as a pass.
3. Run the evidence queries in `queries/` over the last 30 to 90 days in the workspace the tenant logs to. Save the output as text or CSV with the query name and the run date.
4. Set `dedicatedAdmin` for each privileged account. Graph has no such flag, so use the naming rule the customer states and write the rule in the evidence index.
5. Fill in `templates/evidence-request.md` for anything you could not collect, with the person who owes it and a date.
6. Record the collection date. The assessment uses it as "now" for ages such as report-only days and stale guests.

Done when one export and the query outputs are stored, the empty sections are explained and the evidence index lists every file with its date.
