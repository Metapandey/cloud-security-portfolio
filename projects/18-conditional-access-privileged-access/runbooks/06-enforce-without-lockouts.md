# 6. Enforce without lockouts

Goal: turn on one policy at a time, ring by ring, with a way back.

## Steps

1. Pull the report-only numbers per ring (`queries/report-only-daily-by-ring.kql` and `report-only-failures-by-ring.kql`) and run the gate:

   ```bash
   python3 scripts/rollout_gate.py exports/report-only-results.json config/baseline.json
   ```

2. Read the verdicts. GO means safe for that ring. HOLD means fix the cause (enrol the device, replace the client, register the key, add a time limited exception). STOP means a break-glass account would fail: fix the exclusion before anything else. WAIT means an earlier ring is not GO.
3. Fill in `templates/enforcement-change-record.md`: policy, ring, owner, window, rollback.
4. Render one policy for the ring and enforce it inside a staffed window:

   ```bash
   python3 scripts/render_policies.py params.json --policy CA-18-01 --ring 0 --state enabled --change-record CHG-0042 --out build
   CHANGE_RECORD=CHG-0042 ./scripts/deploy-policies.sh build --apply
   ```

   `CA-18-01` and `CA-18-02` cover all users, so they go ring by ring. `CA-18-03`, `CA-18-04` and `CA-18-05` target admin roles or the contractors group. Conditional Access cannot intersect those with a ring, so the script refuses them below ring 3. Enforce each one with `--ring 3` once the gate shows GO for every ring.

5. Watch the first hour with `queries/admin-lockout-signals.kql` and `queries/breakglass-signins.kql`. A spike in blocked admins or any break-glass sign-in means roll back.
6. Roll back by rendering the same `--policy` and ring with `--state report-only` and applying it with the same `CHANGE_RECORD`. Always pass `--policy` here: without it all five policies are rendered in report-only. The policy stays in place, so the data keeps coming.
7. Repeat for ring 1, ring 2 and ring 3, never skipping a ring, then start the next policy.

## Done when

- Every policy is enforced for ring 3, or has a dated exception with an owner
- `policy_lint.py` shows no critical finding, and `enforce_sim.py` shows no mismatch
- The change record is closed with the first hour result
