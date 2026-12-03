# Change record for a Conditional Access policy

Use it before any policy moves from report-only to enabled, or any enabled policy changes.

| Field | Value |
|---|---|
| Policy | for example CA001 Block legacy authentication |
| From state to state | enabledForReportingButNotEnforced to enabled |
| Report-only period | start date to end date |
| Sign-ins evaluated and failure rate | numbers from `report_only_review.py` |
| Failures explained | each cause has an owner and a date, or an exception with an expiry |
| Break-glass group excluded | yes or no |
| Expected impact | who could be blocked or prompted |
| Rollback | the exact variable change |
| Rollback tested | yes or no, date |
| Service desk informed | yes or no, date |
| Approver | name |
| Window | date and time |

After the change, note what you watched, for how long, and any calls to the service desk.
