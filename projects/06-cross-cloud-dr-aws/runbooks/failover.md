# Runbook: fail over to the AWS site

Use when the primary Azure environment cannot serve users. All names are examples.

Roles: **Incident lead** decides and records times. **Operator** runs the steps. **Communicator** updates stakeholders.

## 0. Decide

- [ ] Confirm the approved private client network can still resolve the private zone and reach the recovery subnets while the primary site is unavailable. If it cannot, hold the DNS cutover. The external primary health check does not validate this path.

- [ ] Incident lead confirms the primary is down from two places (the DNS health check and a manual test from a different network). A failed health check alone is not enough.
- [ ] Incident lead approves the failover and writes down the start time. This starts the recovery time clock.
- [ ] If the primary database is still reachable, set the application to read-only or stop writes. This avoids two databases accepting writes (split brain).

## 1. Check replication state

On the DR database:

```sql
SELECT subname, received_lsn, latest_end_lsn, latest_end_time FROM pg_stat_subscription;
```

Write down `latest_end_time`. The gap between the last successful replication and the failure is the data you may lose. Do not skip this, it is your recovery point evidence.

## 2. Promote the DR database

Detach it from the primary so it accepts writes:

```sql
ALTER SUBSCRIPTION dr_sub DISABLE;
ALTER SUBSCRIPTION dr_sub SET (slot_name = NONE);
DROP SUBSCRIPTION dr_sub;
```

Logical replication does not copy sequence values. Move every sequence past the highest used value, with a margin:

```sql
SELECT setval('orders_id_seq', (SELECT COALESCE(MAX(id), 0) + 1000 FROM orders));
```

Repeat for each sequence. Generate the list with `SELECT sequencename FROM pg_sequences;`.

## 3. Start the application tier

```bash
./scripts/dr-site.sh up <asg-name> 2
./scripts/dr-site.sh status <asg-name> <target-group-arn>
```

Wait until the targets are `healthy`. Point the application at the DR database endpoint in its configuration store, then restart if it reads settings at start.

## 4. Move traffic

Normally Route 53 switches on its own once the primary health check fails and the load balancer has healthy targets. To force it when the primary is only partly working:

```bash
aws route53 update-health-check --health-check-id <id> --inverted
```

Confirm the record now answers with the load balancer:

```bash
dig +short app.example.com
```

Record TTL is 60 seconds, so most clients move within a few minutes.

## 5. Verify

- [ ] `https://app.example.com/healthz` returns 200
- [ ] Sign in works
- [ ] A test write succeeds and can be read back
- [ ] Background jobs and integrations are running or deliberately paused
- [ ] Monitoring and alerts now point at the DR site

## 6. Close out

- [ ] Communicator tells stakeholders the service is running from DR
- [ ] Incident lead writes down the end time. Recovery time is end time minus start time
- [ ] Data loss is the gap from step 1, plus anything the application knows it did not save
- [ ] Record everything in the DR test or incident report
- [ ] Plan the failback. See `failback.md`

Do not scale the DR site down or change DNS back until the primary is rebuilt and the data is back in sync.
