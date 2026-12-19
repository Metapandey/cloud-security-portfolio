# 5. Remediate and retest

Goal: close the findings in order and show the score moving.

1. Take the wave 1 rows first. Each fix follows the project named in the plan, usually project 18 for Conditional Access and project 19 for PIM and role changes.
2. Make every change through the customer's change process. Turn Conditional Access policies on ring by ring, report-only first, with break-glass exclusions. Never fix several policies in one window.
3. After each batch of fixes, collect a new export and run the assessment again. Keep the old findings file so the report can show the trend.
4. Compare two runs by status:

   ```bash
   python3 scripts/assess.py config/assessment-standard.json before.json --json before-findings.json
   python3 scripts/assess.py config/assessment-standard.json after.json --json after-findings.json
   ```

5. A finding closes when the new export shows PASS. A fix that cannot be proved by the export needs a note saying how it was checked.
6. Repeat every quarter, or after a large change such as a merger or tenant migration. Add a new control to the standard when a new risk appears, and run `check_assessment.py` so the standard stays consistent.

Done when no Critical or High finding is a GAP, every PARTIAL has a dated owner, and the next assessment is in the calendar.
