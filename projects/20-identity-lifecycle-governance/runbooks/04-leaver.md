# 4. Leavers

Goal: on the leave date the person cannot sign in, holds no access, and nothing they own is lost.

## Steps

1. Load the leave dates from HR into the `Leavers` watchlist in Sentinel (UPN as the search key, a `LeaveDate` column). The two leaver queries need it.
2. Run the plan. A LATE row means the account is still enabled after the leave date. Do that row first, today:

   ```bash
   python3 scripts/jml_plan.py config/lifecycle-standard.json hr/feed.csv exports/users.json exports/assignments.json --emit tasks
   ```

3. On the leave date the workflow, or you by hand, runs the day 0 tasks in this order: disable the account, revoke all refresh tokens, cancel pending requests, remove every access package, remove from groups and Teams.
4. Privileged roles are removed through PIM (project 19), not by the workflow. The plan lists them in the note.
5. After the licence retention period the licences are removed. After the longer period the account is deleted. Before the delete:
   - transfer ownership of groups, sites and applications the person owned
   - give direct reports a new manager
   - confirm the mailbox is handled as the retention rule says (convert, share or hold)
6. Fill in `templates/leaver-record.md` for any leaver done by hand.
7. Check there was no activity after the leave date:

   ```bash
   # queries/leaver-sign-ins-after-leave.kql and queries/account-enabled-after-leave.kql
   ```

## Done when

- the audit shows no LG-01, LG-02 or LG-12 finding
- the two leaver queries return nothing for people who left more than a day ago

## Notes

A leaver is never put on hold. Disabling and removing access wait for nothing. Ownership and direct reports block only the delete.
