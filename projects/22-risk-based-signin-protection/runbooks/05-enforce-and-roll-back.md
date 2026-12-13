# 5. Enforce and roll back

Goal: switch a ring from report-only to enforced with a written approval and a rehearsed way back.

1. Check the gate and the readiness result for the ring on the day. Both must be clean.
2. Fill in `templates/risk-policy-change-record.md` and get it approved.
3. Test the break-glass account in a private window the day before.
4. Render and apply the ring as enforced:

   ```bash
   python3 scripts/render_policies.py params.json --ring 1 --state enabled --change-record CHG-0042 --out build
   CHANGE_RECORD=CHG-0042 ./scripts/deploy-policies.sh build --apply
   ```

5. Watch `queries/blocked-by-risk-policy.kql` and `queries/mfa-registration-stuck.kql` for the first day. A blocked admin is expected. A blocked ordinary user is a case for the desk.
6. Rollback: set the policy back to report-only by rendering without `--state enabled` and applying again. Say so in the change record before you start.

Done when the ring has run a week with no stuck user and the change record is closed.
