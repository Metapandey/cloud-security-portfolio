# 3. Geofencing and the client app scoping gap

Goal: a country block that stops every way in, and proof from sign-in logs that it does.

## The pattern that fails

A policy blocks sign-ins from a list of countries. It is created from a template that targets browser sessions only, because that is what the first test used. Sign-ins from desktop and mobile apps, and from older protocols, never match the policy, so they succeed from the blocked countries. The policy shows as enabled and the browser test passes, so nobody looks again.

## Steps

1. Run the static check on your export. `CA-02` and `CA-03` flag a location block that ignores client app types or cloud apps:

   ```bash
   python3 scripts/policy_lint.py exports/ca-policies.json config/baseline.json
   ```

2. Pull the evidence from sign-in logs with `queries/geofence-gap-signins.kql`. Any row whose client is not `Browser` and whose Conditional Access status is `notApplied` is the gap in action.
3. Run the diagnosis on an export of those sign-ins:

   ```bash
   python3 scripts/geofence_gap.py exports/ca-policies.json exports/locations.json exports/signins.json config/baseline.json
   ```

   It names the cause for each group of sign-ins: client app type not in scope, report-only policy, excluded group or no policy.
4. Fix the policy: `clientAppTypes` set to `all`, applications set to `All`, users set to `All` with only the break-glass and exception groups excluded. Render the fixed template (`CA-18-01`) in report-only first.
5. Rerun the diagnosis after a few days of report-only data. The "client app type not in scope" row should be gone.
6. Handle travellers with the exception group: owner, reason, expiry, review each month.

## Done when

- `geofence_gap.py` finishes with no gap in the last 14 days of sign-ins
- The only successful sign-ins from blocked countries are break-glass or an exception with an expiry
