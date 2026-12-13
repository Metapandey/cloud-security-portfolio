# 6. Weekly review and tuning

Goal: the policies keep matching how people and attackers behave, and decisions leave a trail.

1. Run the lint on a fresh export of the tenant's Conditional Access policies:

   ```bash
   python3 scripts/policy_lint.py config/risk-standard.json exports/ca-policies.json
   ```

2. Run the readiness check again. New starters join without MFA, and new synced users need writeback.
3. Read `queries/risk-detections-by-type.kql`. A type that fires mostly for one office or VPN needs a trusted location or an egress record.
4. Read `queries/risk-dismissals.kql`. Every `adminDismissedAllRiskForUser` and `adminConfirmedUserCompromised` should have a case record.
5. Read `queries/open-risky-users.kql`. Anything open for more than a week gets an owner.
6. Hand real compromises to incident response (project 38) and repeating patterns to detection engineering (project 24).

Done when the weekly run takes under an hour and no open risky user is without an owner.
