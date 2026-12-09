# 3. Joiners and movers

Goal: a new person has the right access on day one and nothing extra, and a person who moves loses the old team's access on time.

## Joiner

1. Run the plan on the HR feed:

   ```bash
   python3 scripts/jml_plan.py config/lifecycle-standard.json hr/feed.csv exports/users.json exports/assignments.json --emit tasks
   ```

2. For every BLOCKED row, send the reason back to HR. Do not create the account by hand to get round it. The usual reasons are no manager, no end date for a contractor and a contractor term over the limit.
3. For every READY row the account is created from the HR record, disabled, with manager, department and dates. The pre-hire workflow sends a Temporary Access Pass to the manager. The account is enabled on the start date.
4. On day one check the new person can sign in and has the baseline and department packages. Nothing else.

## Mover

1. The same plan lists movers. A HOLD means the person has direct reports. Name their new manager in the HR system first, then run the move.
2. The department package for the new team is assigned by rule. The package for the old team stays for the grace period (14 days in the sample standard) so work in progress is not cut off, then it is removed.
3. Requested packages (resource and sensitive) are not carried over. The new manager is told, and the person asks again if they still need them. The plan lists each one.
4. After the grace period, run the audit and confirm there is no LG-03 finding for the person:

   ```bash
   python3 scripts/lifecycle_audit.py config/lifecycle-standard.json exports/users.json exports/assignments.json exports/reviews.json
   ```

## Done when

- no BLOCKED or HOLD row older than a week
- the audit shows no LG-03 and no LG-07 finding
