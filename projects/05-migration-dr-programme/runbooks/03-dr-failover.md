# DR failover and failback runbook

For applications protected with Azure Site Recovery. Targets come from `templates/tiers.json`.

## Declare
- [ ] Incident lead confirms the primary site or region cannot serve the application
- [ ] Decision recorded: who, when, which recovery point (latest or last app-consistent)

## Fail over
1. Open the recovery plan for the application group in the vault.
2. Run a failover to the chosen recovery point. Recovery plans start machines in order (data tier, application tier, web tier).
3. Check network: NSGs, route tables, DNS or Traffic Manager or Front Door records.
4. Run smoke tests and have the application owner confirm.
5. Record the time to recover against the RTO and the age of the recovery point against the RPO.

## Run on the secondary
- Backup and monitoring must be on at the secondary
- Keep a change freeze on the primary until failback is planned

## Fail back
1. Fix the primary site or region.
2. Reverse replication from the secondary to the primary and wait for a healthy state.
3. Plan a window. Stop writes, run the planned failover back, check data and smoke tests.
4. Re-enable replication to the secondary and run a test failover to prove protection is back.

## Always
Test failovers use an isolated network and never touch production. Clean up test machines after each test.
