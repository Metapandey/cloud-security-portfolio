# Go-live validation

Run before any production user is moved. Use `templates/performance-validation-record.md` for results.

## Pilot

- [ ] 10 percent of users, covering every role and the heaviest application mix
- [ ] Pilot lasts at least one working week and includes a month end or other known busy event if possible
- [ ] Pilot users have a way to report problems in one place

## Measure

1. Logon time: P50 and P95 from `queries/logon-duration.kql`. Target set per customer, for example P95 under 60 seconds.
2. CPU, memory and disk queue on session hosts at peak (Azure Monitor metrics or VM insights). Sustained CPU over 80 percent at pilot load means the host is too small or has too many sessions.
3. Profile share: latency and throttling metrics on the file share during the morning logon peak.
4. Application checks: each business application opens, prints, saves to its network location and authenticates.
5. Network: round trip time from the user sites to the region, and RDP shortpath status where used.
6. Graphics and video: test Teams calls, screen share and any media workload with the media optimisation in place.

## Load test

Simulate the concurrent user count from sizing with a logon storm in the ramp-up window. Check that the scaling plan starts hosts in time, that logon time stays inside target, and that the profile share does not throttle. Repeat with one host switched off to prove the spare capacity is enough.

## Go or no go

- [ ] All checks inside target, or each miss accepted in writing by the owner
- [ ] Support runbooks handed to the service desk
- [ ] Rollback plan: users can still use the previous access method for at least two weeks
- [ ] Monitoring and alerts live
