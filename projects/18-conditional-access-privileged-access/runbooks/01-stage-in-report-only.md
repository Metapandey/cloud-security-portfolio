# 1. Stage the policies in report-only

Goal: every policy exists, excludes the emergency accounts and is evaluating real sign-ins, with nobody affected.

## Steps

1. Create the groups: break-glass, exceptions, contractors and three ring groups (IT team, pilot users, first staff wave). Put the two emergency accounts in the break-glass group before anything else.
2. Copy `config/params.example.json` to `params.json` and fill in your group and location IDs.
3. Render and lint:

   ```bash
   python3 scripts/render_policies.py params.json --out build
   python3 scripts/policy_lint.py exports/ca-policies.json config/baseline.json   # your tenant today
   python3 scripts/policy_lint.py build config/baseline.json                      # what you are about to add
   ```

   Export the tenant policies first (project 17 has `scripts/collect-entra-exports.sh`). Lint the tenant before you add anything, so you know what is already enforced and which policies lack the break-glass exclusion.
4. Replay your scenarios against the rendered set with `enforce_sim.py`. Add one scenario for every group of people you worry about. Fix the policies or the expectation until the run has no mismatch.
5. Dry run the deployment, then apply. Report-only is the default:

   ```bash
   ./scripts/deploy-policies.sh build
   ./scripts/deploy-policies.sh build --apply
   ```

6. Load the ring membership into a watchlist named `rollout-rings` and the admin accounts into `admin-accounts`.

## Done when

- Every `CA-18-*` policy shows `enabledForReportingButNotEnforced`
- `policy_lint.py` shows no `CA-01` finding for any policy in the tenant, not only ours
- The break-glass sign-in alert from `queries/breakglass-signins.kql` is live and reaches two people
