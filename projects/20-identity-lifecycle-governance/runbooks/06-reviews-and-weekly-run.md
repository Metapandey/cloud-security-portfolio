# 6. Access reviews and the weekly run

Goal: nobody keeps access because nobody looked.

## Reviews

1. Each policy renders with its own review (`reviewSettings` in `policy.json`): baseline and department yearly, requested packages every six months, sensitive and guest packages every quarter. Reviewers are the manager, the package owner or the sponsor, with a fallback group.
2. Reviewers see a recommendation and must give a reason for sensitive packages. No answer removes access for requested packages and keeps it for rule based ones, because the rule would add it back.
3. Record each completed review in `templates/quarterly-review-record.md`: who decided, how many removed, how many never answered.
4. A review with under 80% decided is a finding (LG-10). Ask the owner why before the next cycle.

## Weekly run (under an hour)

1. Export users, assignments and review status. Run `lifecycle_audit.py`. Fix CRITICAL and HIGH findings the same day.
2. Run `jml_plan.py` on the new HR feed. Send BLOCKED reasons to HR.
3. Look at `queries/access-package-requests.kql` and `queries/lifecycle-workflow-runs.kql` for failures.
4. Add every exception to the register in `templates/quarterly-review-record.md` with an owner and an end date.

## Done when

- the weekly run takes under an hour and no finding is left without an owner
- every package has a completed review inside its frequency
