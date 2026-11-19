# Assessment runbook

Goal: know what exists, what it depends on and how much downtime each application can take, before any wave is planned.

## Inputs
- Access to hypervisor, cloud account or discovery tool for each source (on-premises, AWS, Google Cloud, private cloud)
- A named owner for every application

## Steps
1. **Inventory.** Export servers, size, OS, disks and source platform into `templates/inventory.csv`. Add the application and owner for each row.
2. **Dependencies.** For each application list what it calls and what calls it in `templates/dependencies.csv`. Use network flow data for a full business cycle (at least one month-end) so batch jobs show up. Confirm the list with owners.
3. **Tier.** Agree a tier per application with its owner using `templates/tiers.json`. The tier sets the RTO, RPO, replication pattern and test frequency.
4. **Readiness.** Flag unsupported operating systems, shared disks, licence terms that block a move, and hardcoded IPs.
5. **Landing zone check.** Confirm the target subscription, network ranges and policy baseline exist (see project 04).
6. **Plan.** Run `scripts/wave_planner.py`, then review the waves with owners and adjust for change windows.

## Exit criteria
- Every server has an application, owner and tier
- Every dependency was confirmed by an owner
- Wave plan reviewed and dated
