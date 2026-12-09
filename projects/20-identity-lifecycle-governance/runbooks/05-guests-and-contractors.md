# 5. Guests and contractors

Goal: every outside person has a sponsor, an end date and a reason, and loses access when they stop using it.

## Guests

1. Guests get access only through a guest package. The package needs the sponsor to approve. The sponsor must be an employee.
2. Run the audit weekly. LG-05 is a guest without a sponsor, LG-06 is one who has gone quiet:

   ```bash
   python3 scripts/lifecycle_audit.py config/lifecycle-standard.json exports/users.json exports/assignments.json exports/reviews.json
   ```

3. For a guest with no sponsor, find out who invited them. If nobody can say, remove their access, keep the account for 30 days and delete it.
4. For an inactive guest (90 days in the sample standard), ask the sponsor in one message. No answer in a week means removal.
5. Invitations pending for more than 30 days are cancelled and sent again if still needed.
6. Compare with real activity using `queries/guest-activity.kql`.

## Contractors

1. A contractor record without an end date does not become an account (the plan marks it BLOCKED). The sample standard allows 180 days. Longer terms need a written reason and a second approver.
2. The contractor baseline package expires with the term and is reviewed every 90 days by the manager.
3. A contractor who becomes an employee is a mover: change the worker type in HR, and the baseline package changes by rule.

## Done when

- the audit shows no LG-04, LG-05 or LG-06 finding
- every guest package has a review with the sponsor as reviewer
