# Well-Architected review of the migration and DR programme

The programme is reviewed against the five pillars of the Azure Well-Architected Framework. Each row names a design check, how this folder meets it, and the evidence an assessor would ask for. Use it as a review sheet per wave and per application: mark each row met, partly met or gap.

![Pillars and controls](diagrams/05-waf-pillars.svg)

## Reliability

| Design check | How it is met here | Evidence |
|---|---|---|
| Targets are set per workload, not globally | Three tiers with an RTO and RPO each (`templates/tiers.json`), agreed with the application owner | Signed tier per application in the inventory |
| Failure modes are known | Dependency map shows what breaks when something is down (`templates/dependencies.csv`) | Confirmed dependency list |
| Recovery is automated and ordered | Recovery plans start data, then application, then web tier | Recovery plan definition in the vault |
| Recovery is tested | Test failover in an isolated network before cutover and on a schedule after (`runbooks/03-dr-failover.md`) | Completed `templates/dr-test-report.md` per test |
| Cutover can be undone | Rollback criteria and a named point of no return (`runbooks/02-rollback.md`) | Approved change record |
| Replication health is watched | Health and lag queries against the RPO target (`queries/asr-health.kql`) | Alert on unhealthy items and breach of RPO |

## Security

| Design check | How it is met here | Evidence |
|---|---|---|
| Recovery data is protected from deletion | Vault soft delete always on, immutability available (`bicep/recovery-vault.bicep`) | Vault settings export |
| Vault is not on the public internet | Public network access disabled on the vault, private endpoints for replication traffic | Vault network settings |
| Test failovers cannot reach production | Isolated network for tests, clean up after each test | Test report records the network used |
| Recovered machines meet the same policy | Target is the landing zone with its policy baseline (project 04) | Policy compliance of the target subscription |
| Changes are traceable | Vault diagnostics go to Log Analytics | Workspace tables for jobs and events |

## Cost Optimization

| Design check | How it is met here | Evidence |
|---|---|---|
| Spend follows criticality | Continuous replication only for tiers 1 and 2, backup and restore for tier 3 | Tier per application against protection used |
| Machines are sized on evidence | Assessment captures cores, memory and disk for sizing, then resize after hypercare | Before and after sizes |
| Source estate is retired | Source machines kept off until a retention date, then removed | Decommission list with dates |
| DR spend is visible | Cost tag on vault and recovery resources | Cost report by tag |

## Operational Excellence

| Design check | How it is met here | Evidence |
|---|---|---|
| Work is repeatable | One runbook per stage, one wave plan generator | `runbooks/` and `scripts/wave_planner.py` |
| Infrastructure is code | Vault and policy defined in Bicep | Source control history |
| Learning feeds back | Lessons recorded after each wave and each DR test | Updated runbooks |
| Ownership is clear | Owner for every application and for each step in the cutover table | Owner column in inventory and runbook |

## Performance Efficiency

| Design check | How it is met here | Evidence |
|---|---|---|
| Baseline exists before the move | Capture CPU, memory, disk and network figures during assessment | Baseline attached to the inventory |
| Sizing is validated before go-live | Test failover includes a load or user acceptance check against the baseline | Test report |
| Network path is planned | Link capacity checked against replication volume and cutover window | Bandwidth calculation in the design |
| Right-sizing after cutover | Review after hypercare and adjust | Resize record |

## Review cadence

Run the review at the end of design, after the pilot wave, and after the first full DR drill. Record gaps as risks with an owner and a date.
