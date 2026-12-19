# 4. Write the report

Goal: give executives one page they can act on and engineers a list they can start on tomorrow.

1. Build the ranked plan from the findings:

   ```bash
   python3 scripts/plan_remediation.py config/assessment-standard.json findings.json --markdown plan.md
   ```

2. Follow `templates/report-outline.md`: summary, score by domain, top five risks in plain words, the ranked plan by wave, what was not assessed and the scope.
3. Write the top five risks as one sentence each, with the consequence. Example: "Two people can act as Global Administrator at any hour with no approval, so a stolen password gives full control."
4. Show evidence as text: the policy name and state, the count and the date. No screenshots, and no user names in the executive summary.
5. Put the projected score after each wave next to the plan. It shows the customer what the first 14 days buys.
6. Mark quick wins. They are the rows with high priority and two days of effort or less.
7. State what was not assessed, with reasons, and what the score does not mean. It is a measure against this standard, not a certification.

Done when the report can be read in ten minutes and each plan row names an owner, a wave and a project or document that explains the fix.
