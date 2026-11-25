# Operations runbook

## Daily

- [ ] `queries/unhealthy-session-hosts.kql` returns nothing, or each row has a ticket
- [ ] `queries/connection-failures.kql` shows no new error code
- [ ] Scaling plan started hosts before the ramp-up peak (`queries/scaling-actions.kql`)

## Image update and host replacement (monthly or on a critical patch)

1. Build and test a new image from the pipeline in a test host pool.
2. Add new hosts built from the image to the production pool.
3. Put old hosts in drain mode so no new sessions land on them.
4. Wait for sessions to end, or send a notice and sign out stragglers at an agreed time.
5. Remove old hosts from the pool, then delete them and their disks.
6. Keep the previous image for rollback until the new one has run for a week.

## User cannot sign in or gets a temporary profile

1. Check Conditional Access in the sign-in log for a block or a failed requirement.
2. Check `queries/profile-container-errors.kql` for locked profile disk errors.
3. If a VHDX is locked by a dead session, sign the old session out, then confirm no host holds the file open. Do not delete the VHDX.
4. If the share is throttling, check share metrics and consider a larger share.
5. Ask the user to sign in again and confirm the profile loads.

## Slow desktop

1. Find the host and its CPU and memory at the time.
2. Check how many sessions were on it against the max session limit.
3. Check for a single process using most of the CPU. End it and note the application.
4. If it is regular, change the session limit, host size or load balancing in the scaling plan.

## Scaling plan change

Change in code (`bicep/main.bicep`), review in a pull request, deploy, then watch the next ramp-up. Use the `no-autoscale` tag on a host to exclude it during maintenance.
