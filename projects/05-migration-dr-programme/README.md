# 05. Migration and disaster recovery programme

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 05: Migration and disaster recovery programme. Move workloads to Azure in planned waves and prove recovery with drills" width="100%"></p>

A way to move workloads into Azure in planned waves from on-premises, AWS, Google Cloud and private cloud, and to protect them once they are there. It covers assessment, dependency mapping, wave planning, replication and cutover, rollback, RTO and RPO targets, DR runbooks and tested failovers. The design is reviewed against the five pillars of the Azure Well-Architected Framework.

All names, IDs and data in this folder are placeholders or synthetic. Nothing here comes from a real customer. The Bicep compiles in this repository's GitHub Actions, but it has not been deployed. The PowerShell script is parsed and linted in this repository's GitHub Actions, but has not been run against a live vault. The Python wave planner was run on the sample data, the JSON files were parsed, and the diagrams were rendered. The KQL table and column names depend on how vault diagnostics are configured, so check them in your workspace first. The Terraform version in `terraform/` passes `terraform fmt` and `terraform validate` in this repository's GitHub Actions workflow (see `docs/terraform-workflow.md` at the repository root), but has not been planned or applied.

## Overview

Most migrations go wrong in the same ways: nobody knew what an application depended on, everything was moved in one weekend, there was no way back, and disaster recovery was a document nobody had tested. This project turns the work into a programme. First find out what exists and how much downtime each application can take. Then group applications into waves so that nothing moves before what it depends on. Replicate, test in isolation, cut over with a written rollback, and prove recovery with scheduled drills.

### At a glance

| | |
|---|---|
| **Scenario** | A data centre or another cloud has to move to Azure, and recovery after the move must be proven, not promised. |
| **Use it when** | You plan a migration of more than a handful of servers, or need RTO and RPO targets with tested failover evidence. |
| **Look elsewhere when** | You move one stateless app (redeploy it instead), or the workload must run active in two regions (design for that, not for recovery). |
| **You get** | A wave planner that orders servers by dependency, a recovery vault in Bicep, replication health checks, runbooks and a DR test report template. |
| **Main tools** | Azure Site Recovery, Bicep, PowerShell, KQL, Python |
| **Effort** | Weeks for a real programme. The tools here give a first wave plan in minutes. |

## Where it is used

- Companies leaving a data centre or consolidating several cloud platforms into Azure
- Regulated organisations (banking, finance, healthcare, legal) that must show recovery targets and test evidence
- Managed services providers that run the same migration method for each new customer
- Teams that need a credible DR plan for workloads that cannot run active-active

## My work on this

This folder is a generic rebuild. The real programmes covered:

- Assessment and dependency mapping across the source estates
- Wave planning and replication cutovers from on-premises, AWS, Google Cloud and private cloud, with Azure Site Recovery
- Rollback plans for each cutover
- RTO and RPO targets, DR runbooks and tested failovers

Not in this folder: customer inventories, discovery tool output, the on-premises replication appliance setup, and application-specific cutover steps. See projects 06 for the AWS failover site and 08 for backup.

## What it contains

| Path | What it is |
|---|---|
| `terraform/` | Terraform for the vault, replication policy, fabrics, mappings and protected VMs |
| `templates/inventory.csv` | Synthetic server inventory with application, source, size, tier and owner |
| `templates/dependencies.csv` | Synthetic application dependency list |
| `templates/tiers.json` | Example RTO and RPO tiers with the protection pattern for each |
| `scripts/wave_planner.py` | Builds migration waves from the two CSV files. Standard library only |
| `templates/wave-plan.sample.csv` | Output of the planner on the sample data |
| `bicep/recovery-vault.bicep` | Recovery Services vault with soft delete, no public access, an Azure to Azure replication policy and diagnostics |
| `scripts/Get-ReplicationReport.ps1` | Read-only replication health report for a vault |
| `queries/asr-health.kql` | Unhealthy replication and RPO breach queries |
| `runbooks/` | Assessment, cutover, rollback and DR failover and failback runbooks |
| `templates/dr-test-report.md` | Evidence template for each DR test |
| `docs/well-architected-review.md` | Review sheet against the five Well-Architected pillars |
| `docs/diagrams/` | Mermaid sources and rendered SVG for all diagrams below |

## Architecture

[![Server inventory and App dependencies feed Group by dependency. Output and review paths show Ordered waves and Capacity constraint.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 05` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Rehearse cutover times and rollback for each dependency group.

### Reference design


### Programme flow

```mermaid
flowchart LR
    A[1. Assess] --> B[2. Design]
    B --> C[3. Plan waves]
    C --> D[4. Replicate]
    D --> E[5. Test]
    E --> F[6. Cut over]
    F --> G[7. Operate]
    G --> H[8. DR drills]
    F -. rollback before point of no return .-> D
    G -. next wave .-> C
```

A larger version with the work done at each step is in `docs/diagrams/01-programme-phases.svg`.

### Target architecture

```mermaid
flowchart LR
    subgraph SRC[Source estates]
      OP[On-premises]
      AWS[AWS]
      GCP[Google Cloud]
      PC[Private cloud]
    end
    VPN[Site to site VPN<br/>or ExpressRoute]
    subgraph AZ[Azure landing zone]
      HUB[Hub VNet]
      SP[Spoke VNets<br/>app, data, private endpoints]
      RSV[Recovery Services vault]
      LAW[Log Analytics<br/>and Defender for Cloud]
      HUB --- SP
    end
    SRC --> VPN --> HUB
    SRC -. replication .-> RSV
    RSV --> SP
    RSV --> LAW
    HUB --> LAW
```

The landing zone is the one built in project 04. See `docs/diagrams/02-target-architecture.svg`.

### Cutover sequence

See `docs/diagrams/03-cutover-sequence.svg`. It shows the stop of writes, the final sync, the failover, the network change, the smoke tests and the go or no go decision, with the rollback branch.

### DR topology

```mermaid
flowchart LR
    USERS([Users]) --> FD[Front Door or<br/>Traffic Manager]
    subgraph PR[Primary region]
      direction TB
      W1[Web tier] --> A1[App tier] --> D1[Data tier]
    end
    subgraph SR[Secondary region]
      direction TB
      RP[Recovery plan]
      D2[Data replica] --> A2[App replica] --> W2[Web replica]
      RP --> D2
    end
    FD --> W1
    FD -. repointed on failover .-> W2
    PR == replication, tier 1 and 2 ==> RSV[(Recovery Services vault)]
    RSV --> RP
    PR -- daily backup, tier 3 --> BK[(Backup vault)]
```

Tier 1 and 2 applications replicate continuously and fail over with a recovery plan that starts the data tier first. Tier 3 applications use backup and restore. See `docs/diagrams/04-dr-topology.svg`.

## Well-Architected alignment

Every design choice maps to a pillar. The full review sheet with evidence is in `docs/well-architected-review.md`, and the pillar diagram is `docs/diagrams/05-waf-pillars.svg`.

| Pillar | What this programme does |
|---|---|
| Reliability | RTO and RPO set per tier, dependency-ordered waves, ordered recovery plans, scheduled failover tests, tested rollback |
| Security | Vault with soft delete and no public access, isolated test networks, recovered machines land under the landing zone policy baseline |
| Cost Optimization | Continuous replication only for tiers 1 and 2, sizing from assessment data, source estate retired on a date |
| Operational Excellence | One runbook per stage, infrastructure as code, health queries, lessons recorded after each wave and test |
| Performance Efficiency | Baseline captured before the move, validation in the test failover, resize after hypercare |

## Use

### 1. Plan the waves

```bash
python3 scripts/wave_planner.py \
  --inventory templates/inventory.csv \
  --dependencies templates/dependencies.csv \
  --max-servers 8 --pilot-apps 2 \
  --out templates/wave-plan.sample.csv
```

Replace the sample CSV files with your own. The planner keeps every application in the same wave as, or a later wave than, the applications it depends on. Applications that depend on each other in a loop are moved together. A small pilot wave of low-criticality applications goes first.

With the sample data the output is:

```
W0: 1 servers  FileShare
W1: 8 servers  Identity, Intranet, Monitoring, Ticketing, CRM
W2: 6 servers  Payroll, Ledger, Reporting
```

Treat the plan as a first draft. Review it with application owners, and move identity and other tier 1 services on their own change window.

### 2. Deploy the vault

```bash
az group create -n rg-contoso-dr -l northeurope
az deployment group create -g rg-contoso-dr \
  --template-file bicep/recovery-vault.bicep \
  --parameters @bicep/recovery-vault.parameters.json
```

Copy `bicep/recovery-vault.parameters.example.json` to `bicep/recovery-vault.parameters.json` and set the workspace ID first. The all-zero subscription ID in the example is a placeholder. The policy in the template is for Azure to Azure replication. On-premises, AWS and Google Cloud sources use a different provider and an appliance, so create those policies and appliances from the portal or the provider documentation.

### 3. Run the programme

Follow `runbooks/00-assessment.md`, then one copy of `runbooks/01-cutover.md` per wave, with `runbooks/02-rollback.md` agreed beforehand. After go-live schedule drills with `runbooks/03-dr-failover.md` and record each one in `templates/dr-test-report.md`.

### Deploy with Terraform

Goes further than the Bicep: besides the vault and replication policy it creates the source and target fabrics, protection containers, the container mapping, an optional network mapping and the cache storage account, and protects any VMs listed in `replicated_vms`. Apply it once with an empty list (wave zero), then add VMs wave by wave. List every data disk of a VM in `data_disks`: Site Recovery replicates only the disks it is given.

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars   # fill in real values, never commit this file
terraform init
terraform plan -out tfplan
terraform apply tfplan
```

Through GitHub Actions: run the `terraform-deploy` workflow with stack `P05_SITE_RECOVERY`. It plans with OIDC and remote state, checks the plan against the project 11 policy rules, and applies the saved plan only after a reviewer approves. The repository CI runs `terraform fmt` and `terraform validate` on this stack on every change. See `docs/terraform-workflow.md` at the repository root.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 05: Assess the estate, Plan the waves, Deploy the vault, Test the pilot wave, Cut over wave by wave, Prove recovery" width="100%"></p>

#### Step 1. Assess the estate

Follow `runbooks/00-assessment.md`. Export servers into `templates/inventory.csv` with an application and owner for each row, list what each application calls and what calls it in `templates/dependencies.csv` using flow data from a full business cycle, and agree a tier per application from `templates/tiers.json`. Confirm the target landing zone and policy baseline exist (project 04).

**Done when:** every server has an application, owner and tier, and owners have confirmed every dependency.

#### Step 2. Plan the waves

Run the planner on your own CSV files. It keeps every application in the same wave as, or a later wave than, what it depends on, and puts a small pilot wave of low-criticality applications first. Treat the output as a draft and review it with application owners. Move identity and other tier 1 services in their own change window.

```bash
python3 scripts/wave_planner.py \
  --inventory templates/inventory.csv \
  --dependencies templates/dependencies.csv \
  --max-servers 8 --pilot-apps 2 \
  --out templates/wave-plan.sample.csv
```

**Done when:** the wave plan is reviewed with owners and dated.

#### Step 3. Deploy the vault

Copy `bicep/recovery-vault.parameters.example.json` to `bicep/recovery-vault.parameters.json` and set the workspace ID. The template's policy is for Azure to Azure replication. On-premises, AWS and Google Cloud sources need a different provider and an appliance, set up from the portal or provider documentation. With Terraform, apply once with an empty `replicated_vms` list, then add VMs wave by wave. List every data disk of a VM in `data_disks`: Site Recovery replicates only the disks it is given.

```bash
az group create -n rg-contoso-dr -l northeurope
az deployment group create -g rg-contoso-dr \
  --template-file bicep/recovery-vault.bicep \
  --parameters @bicep/recovery-vault.parameters.json
```

**Done when:** the vault exists with soft delete on, no public access and diagnostics going to the workspace.

#### Step 4. Test the pilot wave

Replicate the pilot wave and check health with the read-only report, then run `queries/asr-health.kql` in the workspace (check the table and column names against your diagnostics first). Run a test failover into an isolated network so there are no duplicate addresses or writes to production data.

```bash
pwsh scripts/Get-ReplicationReport.ps1 -VaultResourceGroup rg-contoso-dr -VaultName rsv-contoso-dr
```

**Done when:** the report exits 0, the first query returns no rows and the test failover is signed off.

#### Step 5. Cut over wave by wave

Use one copy of `runbooks/01-cutover.md` per wave, with `runbooks/02-rollback.md` agreed before the window. State the point of no return in the change record and get the decision maker to accept it. Keep source machines off, not deleted, so rollback stays a power-on. For Terraform changes, run the `terraform-deploy` workflow with stack `P05_SITE_RECOVERY`, which applies only after a reviewer approves the plan.

**Done when:** the pilot wave is live, lessons are recorded and each later wave has approved rollback criteria before it starts.

#### Step 6. Prove recovery

After go-live, schedule drills with `runbooks/03-dr-failover.md` and record each one in `templates/dr-test-report.md` against the RTO and RPO targets. Use the second query in `queries/asr-health.kql` to find machines whose recovery point is older than 15 minutes, the tier 1 target. Complete `docs/well-architected-review.md` and record gaps as risks. Retire source machines on the agreed date.

**Done when:** the first DR drill report is filed, gaps are assigned and the source machines have a retirement date.

<!-- rollout:end -->

## Verify

```bash
pwsh scripts/Get-ReplicationReport.ps1 -VaultResourceGroup rg-contoso-dr -VaultName rsv-contoso-dr
```

Expected: a table of replicated machines, exit code 0 when every machine is healthy, and a warning with exit code 1 when any machine is not.

Run `queries/asr-health.kql` in the workspace. The first query should return no rows when replication is healthy. The second returns machines whose recovery point is older than 15 minutes, the tier 1 target.

## Design decisions

| Decision | Reason |
|---|---|
| Tiers with fixed RTO and RPO | Different applications need different protection, and paying for the top tier everywhere wastes money. |
| Dependencies drive the waves | Moving an application before what it calls, or what calls it, breaks it in ways that are hard to diagnose at 3 am. |
| Pilot wave first | A low-risk application proves the network, the replication and the runbook before anything critical moves. |
| Source machines kept off, not deleted | Rollback stays a power-on until the retention date. |
| Test failovers in an isolated network | Tests can run any time without duplicate addresses or writes to production data. |
| Vault in the DR region with no public access | Recovery data stays out of reach of an attacker on the internet, and a regional outage does not take the vault with it. |
| Wave planner in plain Python | It runs anywhere, the logic is easy to read and review, and the input is a CSV that owners can edit. |

## Checklist

- [ ] Inventory complete, every server has an application, owner and tier
- [ ] Dependencies confirmed by owners over a full business cycle
- [ ] RTO and RPO agreed and signed per application
- [ ] Landing zone and policy baseline in place
- [ ] Wave plan reviewed and dated
- [ ] Pilot wave cut over and lessons recorded
- [ ] Rollback criteria and point of no return approved for each wave
- [ ] Test failover passed and signed off before each cutover
- [ ] First DR drill run, report filed, gaps assigned
- [ ] Well-Architected review completed and gaps recorded as risks
- [ ] Source machines retired on the agreed date

## Going further

Add automated test failovers on a schedule with an Automation runbook, alerts on RPO breach from the health query, cost reporting by wave, and a recovery plan per application group with pre and post scripts for DNS and smoke tests. For the AWS failover site and Terraform build see project 06.
