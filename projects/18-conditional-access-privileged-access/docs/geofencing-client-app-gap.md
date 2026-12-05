# Why a country block can pass its test and still leak

A Conditional Access policy applies when every condition matches: user, application, client app type, location, device and risk. A condition that is narrower than you meant is a way around the policy.

## What happened in the pattern this project models

A country block was created and tested from a browser. The test was blocked, so it looked finished. The policy had been scoped to the browser client type only. Desktop apps, mobile apps and older protocols from the same countries did not match, so those sign-ins were allowed. The sign-in logs showed them as successful with Conditional Access status `notApplied`.

## How to find it

1. Static: `policy_lint.py` check `CA-02` flags any block policy with a location condition that does not list every client app type or `all`.
2. Evidence: `queries/geofence-gap-signins.kql` lists successful sign-ins from the blocked countries by client app.
3. Cause: `geofence_gap.py` asks every geofence policy why it did not stop a sign-in and names the cause.

## Causes the diagnosis separates

| Cause | What it means | Fix |
|---|---|---|
| CLIENT_APP_NOT_IN_SCOPE | The policy lists some client app types, not this one | Set client app types to all |
| APP_NOT_IN_SCOPE | The policy covers some cloud apps | Include all cloud apps |
| REPORT_ONLY | The policy would have blocked it, but is not enforced yet | Enforce through the rings |
| USER_EXCLUDED | An excluded group matched | Expected for break-glass, an exception with an expiry otherwise |
| USER_NOT_IN_SCOPE | The user is outside the policy target | Target all users or the ring being enforced |
| NO_POLICY | No geofence policy exists | Create it |

## Design rule

For a block policy, scope as wide as possible and carve out exceptions in groups. For a grant policy, scope narrowly and prove it with report-only. A narrow block policy gives false comfort.
