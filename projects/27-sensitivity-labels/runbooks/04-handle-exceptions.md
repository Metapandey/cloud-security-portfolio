# 4. Handle exceptions

Goal: let the business keep a setting it needs, with an owner, a reason and an end date, and take the exception away on time.

Typical label exceptions are a team whose macro workbooks fail on the mandatory save prompt, a group that needs long offline access to encrypted files, and a project team that shares with an agency from personal devices.

1. The requester fills in `templates/exception-request.md`. It names the control, the smallest scope that needs it, the reason, the compensating control and an owner who is a person or a team.
2. The approver checks four things: the scope is as small as it can be, the compensating control exists, the end date is within 180 days and the control is not Critical.
3. Add one row to the register. The checker reads these columns: `exception_id`, `control_id`, `scope`, `reason`, `compensating_control`, `owner`, `approved_by`, `approved_on`, `expires_on` and `ticket`.
4. Run the checker with the register.

   ```bash
   python3 scripts/check_labels.py config/label-standard.json labels-export.json --exceptions exception-register.csv
   ```

5. Read the register table at the end of the output.

   | State | Meaning | Action |
   |---|---|---|
   | ACTIVE | Valid and not expired. The control shows EXCEPTION and still counts as open risk | Keep the warning 30 days before the end date |
   | EXPIRED | The end date has passed. The control is FAIL again | Fix the setting or renew with a new review |
   | INVALID | A field is empty or the dates break the policy. The control stays FAIL | Return it to the requester |
   | STALE | The control passes now | Remove the row |

6. A renewal is a new request with a fresh review, not an edit of the end date.

Done when every FAIL on a needed setting is an ACTIVE exception or has a dated fix, and no row is EXPIRED, INVALID or STALE.
