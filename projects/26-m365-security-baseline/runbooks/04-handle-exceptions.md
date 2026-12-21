# 4. Handle exceptions

Goal: let the business keep a risky setting for a good reason, for a short time, with an owner.

1. The requester fills in `templates/exception-request.md`: the control, the scope (the smallest group or site that needs it), why, the compensating control and an end date.
2. The approver checks four things: the scope is narrow, the compensating control is real and tested, the end date is within 180 days, and the control is not Critical. The checker rejects the others.
3. Add one row to the exception register with an ID, the ticket and the approval date. The owner is a person or team, never a shared mailbox.
4. Run `scripts/check_baseline.py`. The control changes from FAIL to EXCEPTION. It still counts against the score, because the risk is open.
5. Thirty days before the end date the report shows "expires in N days". The owner either fixes the setting, or the approver renews with a new row and a new reason.
6. After the end date the control goes back to FAIL by itself. Nobody has to remember.
7. When a control passes and still has an exception, the report calls it stale. Remove the row.

Done when every FAIL on a control that the business needs is either an EXCEPTION with an owner and a date, or has a fix scheduled.
