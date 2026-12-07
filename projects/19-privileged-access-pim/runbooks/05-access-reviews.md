# 5. Run access reviews for privileged roles

Goal: someone other than the holder confirms, on a schedule, that each assignment is still needed.

## Steps

1. Render the review definitions (they are written next to the role settings by `render_pim_rules.py`). Each one covers eligible and active assignments to one role, with two reviewers from a group, a seven day window, justification on approval, no default decision, and automatic apply.
2. Create one review per role, once:

   ```bash
   az rest --method post --url "https://graph.microsoft.com/v1.0/identityGovernance/accessReviews/definitions" \
     --headers "Content-Type=application/json" --body @build/global-administrator/review.json
   ```

3. Frequency follows the tier: every 90 days for tier 0, 180 days for the rest in the example catalog.
4. Reviewers decide with the activation history in hand. Run `activation_review.py` first. An eligible assignment that was never activated in 90 days (`AR-07`) is the strongest reason to remove.
5. Record each completed review with `templates/privileged-access-review.md`.

## Do not

- Let the holder review their own access
- Leave the default decision as approve
- Run a single review for several roles, so one overdue role hides behind a done one

## Done when

- `pim_audit.py` shows no `PA-06` finding
