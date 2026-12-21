# 5. Monthly drift review

Goal: notice when someone changes a baseline setting, and why.

1. Collect a new export and keep last month's.
2. Compare them.

   ```bash
   python3 scripts/compare_exports.py config/baseline-standard.json last-month.json this-month.json
   ```

   The command exits with 1 when a control regressed, which is a good trigger for a scheduled pipeline to raise a ticket.
3. For each REGRESSED row, run `queries/Q-03-admin-setting-changes.kql` to see who changed it and when. Sharing and Teams settings do not all appear in that query, so also check the SharePoint and Teams admin audit entries in the audit search.
4. Decide for each regression: was there a change record? If yes, record it as an exception or fix the setting. If no, treat it as a possible incident and ask the person.
5. Run `queries/Q-05-audit-ingestion-gaps.kql`. Days with no events mean the evidence for the month is incomplete.
6. Review the exception register: expiring rows, expired rows, stale rows.
7. Save the report and the register with the date. The trend of the score by area is what a CISO or auditor will ask for.

Done when every regression has an owner and an outcome, and the report is stored.
