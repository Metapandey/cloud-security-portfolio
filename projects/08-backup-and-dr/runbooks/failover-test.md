# Disaster recovery failover test (Site Recovery)

Use this for gold and silver servers that replicate to a secondary region. Always run a **test failover** first. A test failover brings the replica up in an isolated network and leaves production running.

## Prepare

- [ ] Recovery plan exists and lists machines in boot order (databases, then application, then web) with any manual or script steps
- [ ] A test virtual network exists in the DR region with no route to production
- [ ] Replication health is Healthy and the RPO shown is inside the tier target (`queries/asr-replication-health.kql`)
- [ ] Owners of the applications are available and have a list of checks
- [ ] Change approved, window agreed, rollback understood

## Test failover

1. In the vault, open Recovery Plans, choose the plan, then Test failover.
2. Pick the latest processed recovery point and the isolated test network.
3. Watch the job. Record the time each group of machines became reachable.
4. Application owners run their checks: login, a read, a write, a report, a job run.
5. Record the measured RTO and the age of the recovery point used (the effective RPO).
6. Run Cleanup test failover and add notes. Confirm the test machines are gone.

## Planned failover (full)

Only after the test passes and the business approves.

1. Announce the window. Stop writes at the source (stop the application tier first).
2. Run the recovery plan failover with "shut down machines before failover" for zero data loss.
3. Commit the failover once checks pass. Re-protect the machines back to the source region.
4. Update DNS, load balancers and any allow lists that point at the old region.

## Failback

1. Check re-protection finished and replication is healthy in the reverse direction.
2. Run a planned failover back to the primary region in a window.
3. Commit, re-protect again to the DR region, and update DNS and allow lists.
4. Confirm replication health is back to normal in the original direction.

## Rollback

If a step fails before commit, stop and use the "change recovery point" or cleanup option, restart the source machines and confirm production is intact. Record what failed.

## Evidence to keep

Date, recovery plan, recovery point time, start and end times per group, checks run by whom, result, issues, follow up actions. Use `templates/restore-test-record.md`.
