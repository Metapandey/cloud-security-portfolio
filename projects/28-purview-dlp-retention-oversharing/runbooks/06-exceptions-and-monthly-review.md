# 6. Handle exceptions and review monthly

Goal: let the business keep a setting it needs, with an owner, a reason and an end date, and catch drift every month.

## Exceptions

Typical examples are a contact centre that sends account numbers to a partner until a script is reworked, campaign sites that rely on company-wide links, and a long project with supplier guests.

1. The requester fills in `templates/exception-request.md`. It names the control, the smallest scope, the reason, the compensating control and an owner who is a person or a team.
2. The approver checks four things: the scope is as small as it can be, the compensating control exists, the end date is within 180 days and the control is not Critical.
3. Add one row to the register. The checker reads these columns: `exception_id`, `control_id`, `scope`, `reason`, `compensating_control`, `owner`, `approved_by`, `approved_on`, `expires_on` and `ticket`.
4. Run the checker with the register and read the register table at the end.

   | State | Meaning | Action |
   |---|---|---|
   | ACTIVE | Valid and not expired. The control shows EXCEPTION and still counts as open risk | Keep the warning 30 days before the end date |
   | EXPIRED | The end date has passed. The control is FAIL again | Fix the setting or renew with a new review |
   | INVALID | A field is empty or the dates break the policy. The control stays FAIL | Return it to the requester |
   | STALE | The control passes now | Remove the row |

5. A renewal is a new request with a fresh review, not an edit of the end date.

## Monthly review

1. Collect the tenant and check it.

   ```powershell
   ./scripts/export-dlp-config.ps1 -TenantName contoso -OutFile dlp-export.json
   ```

   ```bash
   python3 scripts/check_dlp.py config/dlp-standard.json dlp-export.json --exceptions exception-register.csv --markdown report.md
   ```

2. Rebuild the sharing inventory and run the oversharing report. Compare the Critical and High counts with last month.
3. Run `queries/Q-01` to `Q-05` and read the overrides, the new Anyone links and the policy changes.
4. Re-run the test cases and, every quarter, the lab sheet.
5. Fill in `templates/monthly-review.md`. Every regression gets an owner and an outcome.

Done when every FAIL on a needed setting is an ACTIVE exception or has a dated fix, no row is EXPIRED, INVALID or STALE, and the review is stored outside any public repository.
