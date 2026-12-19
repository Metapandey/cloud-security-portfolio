# 3. Score and review findings

Goal: turn the export into pass, partial and gap findings that the customer can check and agree.

1. Run the assessment:

   ```bash
   python3 scripts/assess.py config/assessment-standard.json tenant-export.json --json findings.json --markdown findings.md
   ```

2. Read each PARTIAL and GAP finding with the evidence line next to it. Open the policy, role or setting in the portal and confirm the evidence is right. Fix collector mistakes before the customer sees them.
3. Use the same meaning for each status every time:
   - **PASS**: the control is met as written in the standard.
   - **PARTIAL**: the control exists but is weaker than the standard, for example a policy in report-only, plain MFA where a strength is asked for, or a review that runs yearly where the standard says every six months.
   - **GAP**: the control does not exist, or the failure is large enough that it gives no protection.
   - **NOT ASSESSED**: the data was not available. Say why and who owes it.
4. Walk through the findings with the named contact. For each disagreement, write down the compensating control and who owns it. Do not change a status unless the evidence changes. If the customer accepts the risk, record it with `templates/finding-record.md` and keep the status.
5. Record exceptions that stay: the object, the reason, the owner and an end date.
6. Run the checker so the standard, queries and sample data still agree if you changed anything:

   ```bash
   python3 scripts/check_assessment.py config/assessment-standard.json --export data/tenant-export.sample.json --expected data/expected-findings.json
   ```

Done when every finding has been seen by the customer contact, every disagreement has a written outcome and no finding is scored from data you did not check.
