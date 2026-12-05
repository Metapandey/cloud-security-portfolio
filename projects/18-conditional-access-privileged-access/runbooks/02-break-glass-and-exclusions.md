# 2. Break-glass accounts and exclusions

Goal: one bad policy cannot lock every administrator out of the tenant.

## Rules

- Two cloud-only emergency accounts on the default `onmicrosoft.com` domain, long random passwords held in two physical places, one with a FIDO2 key held by a different person.
- Both accounts sit in the break-glass group. **Every** policy excludes that group. `policy_lint.py` check `CA-01` covers policies written by other people too.
- Nobody uses them day to day. Any sign-in alerts two people (`queries/breakglass-signins.kql`).
- Test them every quarter and record it in `templates/enforcement-change-record.md` (the test section).
- Use the exception group for people who need a temporary carve out, with an owner and an expiry date. Do not exclude named users.

## What the exclusion does not fix

An excluded account still depends on the tenant being reachable. If sign-in is down for everyone, see your Microsoft support path. Keep the emergency procedure printed, not only in a wiki that needs a sign-in.

## Done when

- The two accounts exist, are in the group, and each signed in successfully in the last quarter
- `enforce_sim.py` shows the break-glass scenario as ALLOW for the rendered policy set
