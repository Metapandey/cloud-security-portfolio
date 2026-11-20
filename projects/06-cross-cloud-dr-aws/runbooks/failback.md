# Runbook: fail back to the primary

Use after a failover, once the primary environment is rebuilt and healthy. Plan a maintenance window. Failing back is a second cutover and carries the same risks as the first.

## 1. Prepare the primary

- [ ] Primary application tier and database are rebuilt and patched
- [ ] The primary database is empty or restorable from a recent copy
- [ ] The VPN tunnel between the sites is up in both directions
- [ ] A rollback decision point is agreed (the time after which you stay on DR rather than retry)

## 2. Copy data back to the primary

The DR database is now the source of truth. Reverse the replication:

1. On the DR database, create a publication for the application tables.
2. On the primary database, restore the schema, then create a subscription to the DR database so the initial data copy runs.
3. Watch it catch up:

```sql
SELECT subname, latest_end_time FROM pg_stat_subscription;
```

Run this for as long as it takes. The DR site keeps serving users meanwhile.

## 3. Cut over in the window

- [ ] Incident lead approves and records the start time
- [ ] Stop writes on the DR application (maintenance page or read-only mode)
- [ ] Wait until replication lag to the primary is zero
- [ ] On the primary database, detach and fix sequences (same statements as step 2 of the failover runbook)
- [ ] Point the application at the primary database and start the primary application tier
- [ ] Verify health, sign in and a test write on the primary

## 4. Move traffic back

If you inverted the health check during the failover, put it back:

```bash
aws route53 update-health-check --health-check-id <id> --no-inverted
```

Check that `dig +short app.example.com` returns the primary address.

## 5. Restore the DR posture

- [ ] Scale the DR application tier to zero: `./scripts/dr-site.sh down <asg-name>`
- [ ] Drop the reverse publication on the DR database
- [ ] Recreate the subscription from the primary to the DR database so replication runs again, then wait for it to catch up
- [ ] Run the checks in `dr-test-report.md` and file the report
- [ ] Hold a review: what took longer than expected, and what to change

## Rollback

If the primary fails verification, keep the DR site live, switch writes back on, undo the DNS change and open an incident for the primary. Do not run two writable databases at once.
