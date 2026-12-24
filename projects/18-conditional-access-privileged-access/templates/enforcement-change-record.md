# Enforcement change record

| Field | Value |
|---|---|
| Change ID | CHG-0000 |
| Policy | CA-18-01 Block sign-ins from blocked countries |
| Ring being enforced | 0 IT team / 1 Pilot users / 2 First staff wave / 3 Everyone |
| Owner | name |
| Window (staffed) | date, start and end time |
| Gate verdict | GO, with the date of the `rollout_gate.py` run attached |
| Simulation | `enforce_sim.py` run attached, no mismatch |
| Break-glass check | Both accounts excluded, alert tested on (date) |
| Known failures and decisions | user, cause, owner, date to fix |
| Rollback | Render the same `--policy` and ring with `--state report-only` and apply. Who does it: name |
| Communication | Message sent to the ring on (date) |

## First hour result

| Check | Result |
|---|---|
| Blocked admin sign-ins (`admin-lockout-signals.kql`) | |
| Break-glass sign-ins | |
| Help desk tickets | |
| Decision | keep / roll back |

## Quarterly break-glass test

| Account | Signed in | Date | Tested by | Alert received |
|---|---|---|---|---|
| breakglass01 | yes / no | | | yes / no |
| breakglass02 | yes / no | | | yes / no |
