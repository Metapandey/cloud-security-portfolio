# 2. Stage in report-only

Goal: see what each policy would do to real sign-ins for at least 14 days per ring before it can touch anyone.

1. Put your group IDs in a copy of `config/params.example.json`. Never commit it.
2. Render ring 0 and read the dry run:

   ```bash
   python3 scripts/render_policies.py params.json --ring 0 --out build
   ./scripts/deploy-policies.sh build
   ./scripts/deploy-policies.sh build --apply
   ```

   Every policy is report-only. The apply step refuses a build made from the example IDs.
3. After a few days run `queries/risk-policy-outcome.kql` and `queries/risky-signins-by-level.kql`.
4. When ring 0 has 14 days, render ring 1 (it includes ring 0) and repeat. Ring 2 follows.
5. Export the daily and would-fail lists with `queries/report-only-by-ring.kql` and run the gate:

   ```bash
   python3 scripts/rollout_gate.py config/risk-standard.json exports/report-only-results.json
   ```

Done when every ring you want to enforce shows GO, and nobody in the "would fail" list has a business need.
