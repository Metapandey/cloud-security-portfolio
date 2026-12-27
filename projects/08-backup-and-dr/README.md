# 08. Backup and disaster recovery

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 08: Backup and disaster recovery. Prove every asset is backed up and can be restored inside its target" width="100%"></p>

Backup and recovery for servers, remote devices and Microsoft 365 data, with retention tiers, replication to a second region, and restore and failover tests that produce evidence. The tooling covers Azure Backup, Azure Site Recovery and a Datto style backup appliance.

All names, IDs and data in this folder are placeholders or synthetic. Nothing here comes from a real customer. The Bicep compiles in this repository's GitHub Actions, but it has not been deployed. The PowerShell scripts are parsed and linted in this repository's GitHub Actions, but have not been run against a live vault. The two Python tools were run against the sample data, and the JSON files were parsed. Test everything in a lab first and expect small API fixes. The Terraform version in `terraform/` passes `terraform fmt` and `terraform validate` in this repository's GitHub Actions workflow (see `docs/terraform-workflow.md` at the repository root), but has not been planned or applied.

## Overview

Most backup failures are found during a restore, when it is too late. This project builds the parts that prevent that: a tier model that ties each asset to an RPO, an RTO and a retention period, a vault set up with soft delete and geo redundancy, backup policies generated from the tiers, a coverage check that finds assets nobody enrolled, log queries that show failures and stale backups, and runbooks and a record template so that every restore and failover test leaves proof.

### At a glance

| | |
|---|---|
| **Scenario** | Backups run, but nobody knows if everything is covered, how old the last good copy is, or how long a restore really takes. |
| **Use it when** | You set up or audit backup and DR for servers, devices and Microsoft 365, or need restore evidence for an audit. |
| **Look elsewhere when** | The workload needs near-zero data loss (design replication at the database layer), or everything is SaaS with its own recovery. |
| **You get** | Retention tiers, a Recovery Services vault in Bicep, tag-based enrolment, a coverage report, KQL alerts and restore and failover runbooks. |
| **Main tools** | Azure Backup, Azure Site Recovery, Datto BCDR, Microsoft 365 backup, Bicep, PowerShell, KQL, Python |
| **Effort** | Half a day to deploy, then a restore test per tier on a schedule. |

## Where it is used

- Banking and finance firms that must show auditors a tested recovery and defined retention
- Healthcare and legal practices that keep records for years and cannot lose recent work
- Hospitality and manufacturing sites where a server or site outage stops operations and the on-site box has to bring systems back quickly
- Managed service providers that run the same backup standard across many customers and need one report of what is protected

## My work on this

This folder is a generic rebuild. The real work, at earlier employers, covered:

- Backup for servers, remote devices and Microsoft 365 data, with retention tiers
- Using Azure Backup, Azure Site Recovery and Datto BCDR for different workloads
- Documenting failovers and testing restores

Not in this folder: any customer inventory, the Datto console configuration, the third party Microsoft 365 backup product setup, replication configuration for specific servers (Site Recovery is covered by the runbook only, not by code), cost figures, and any real schedules or retention values. The tier numbers are examples.

## What it builds

- A tier file with RPO, RTO and retention per tier, and a Python checker for contradictions
- A Recovery Services vault in Bicep with geo redundant storage, cross region restore, soft delete, one backup policy per tier, and diagnostics to Log Analytics
- A PowerShell script that enables backup for VMs from a `backup-tier` tag, and another that starts a safe test restore
- A Python coverage report that compares an inventory with what is protected and flags missing protection, tier mismatch, stale backups and old restore tests
- KQL for failed jobs, stopped protection, RPO breaches, replication health and an alert rule
- Runbooks for restore tests, Site Recovery failover and failback, the backup appliance, and Microsoft 365 restores, plus a test record template

## Architecture

[![Asset inventory and Protection records feed Compare service tiers. Output and review paths show Coverage summary and Overdue restore test.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 08` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Use a timed isolated restore to establish recoverability.

### Reference design


```mermaid
flowchart LR
    subgraph Prod[Primary region]
      VM[Azure VMs]
      OnPrem[On-premises servers]
      Dev[Remote devices]
    end
    subgraph Vault[Recovery Services vault, geo redundant]
      POL[Policies: gold, silver, bronze]
      RP[(Recovery points)]
    end
    subgraph DR[Secondary region]
      REP[Site Recovery replicas]
      TEST[Isolated test network]
    end
    APP[Backup appliance<br/>local copy and cloud copy]
    M365[Microsoft 365 data] --> M365B[(M365 backup service)]
    VM --> POL --> RP
    VM -. replication .-> REP
    REP --> TEST
    OnPrem --> APP
    Dev --> APP
    RP -->|cross region restore| DR
    Vault -->|diagnostics| LAW[(Log Analytics)]
    LAW --> ALERT[Alerts and coverage report]
```

## Restore test flow

```mermaid
sequenceDiagram
    participant O as Operator
    participant V as Vault
    participant S as Scratch network
    participant A as App owner
    O->>V: Request restore of latest point (start timer)
    V->>S: Disks restored to scratch storage
    O->>S: Build VM, boot in isolation
    A->>S: Run application checks
    S-->>O: App answers (stop timer, measured RTO)
    O->>O: Record result, delete scratch resources
```

## Deploy

Check the tier file and the sample coverage report:

```bash
python3 scripts/validate-retention.py config/retention-tiers.json
python3 scripts/backup-coverage.py data/inventory.sample.csv data/protected.sample.csv \
  config/retention-tiers.json 2026-11-25T00:30:00Z
```

The first prints `OK: 4 tiers checked, no problems found`. The second exits 1 and prints 8 findings: a tier mismatch, a stale backup, two unprotected assets, three assets with no restore test and one with an old test. The last argument fixes the clock so the output repeats.

Deploy the vault, then protect VMs:

```bash
az group create -n rg-backup -l westeurope
az deployment group create -g rg-backup -f bicep/main.bicep -p bicep/main.parameters.example.json
```

```powershell
./scripts/Enable-VmBackupByTag.ps1 -VaultResourceGroup rg-backup -VaultName rsv-contoso-backup -WhatIf
./scripts/Enable-VmBackupByTag.ps1 -VaultResourceGroup rg-backup -VaultName rsv-contoso-backup
```

Set the redundancy before the first item is protected, because it cannot be changed after that. Replace the placeholder workspace ID first. Set up Site Recovery replication for gold and silver servers in the portal or with your own automation, then follow `runbooks/failover-test.md`.

### Deploy with Terraform

Same vault and tier policies as the Bicep, plus enrolment: list VMs and their tier in `protected_vms` instead of running the tagging script. Soft delete is always on for new vaults, so it is not a setting.

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars   # fill in real values, never commit this file
terraform init
terraform plan -out tfplan
terraform apply tfplan
```

Through GitHub Actions: run the `terraform-deploy` workflow with stack `P08_BACKUP`. It plans with OIDC and remote state, checks the plan against the project 11 policy rules, and applies the saved plan only after a reviewer approves. The repository CI runs `terraform fmt` and `terraform validate` on this stack on every change. See `docs/terraform-workflow.md` at the repository root.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 08: Tier every asset, Find the coverage gaps, Deploy the vault, Enrol VMs by tag, Test restores, Run it as a control" width="100%"></p>

#### Step 1. Tier every asset

Agree tiers with the business, replacing the example numbers in `config/retention-tiers.json` with real RPO, RTO, legal and cost needs, and give every asset an owner and a tier. `docs/retention-tiers.md` explains each layer. Check the tier file for contradictions.

```bash
python3 scripts/validate-retention.py config/retention-tiers.json
```

**Done when:** the checker prints OK and every asset in the inventory has an owner and a tier.

#### Step 2. Find the coverage gaps

Export the real inventory and protected list in the format of `data/inventory.sample.csv` and `data/protected.sample.csv`, then run the coverage report. It flags missing protection, tier mismatches, stale backups and old restore tests, and exits 1 on any finding.

```bash
python3 scripts/backup-coverage.py data/inventory.sample.csv data/protected.sample.csv \
  config/retention-tiers.json 2026-11-25T00:30:00Z
```

**Done when:** every finding in the first report has an owner and a fix date.

#### Step 3. Deploy the vault

Replace the placeholder workspace ID, then deploy the vault from `bicep/main.bicep` or `terraform/`. Set the storage redundancy before the first item is protected, because it cannot be changed after that. Keep backup admin roles separate from server admin roles.

```bash
az group create -n rg-backup -l westeurope
az deployment group create -g rg-backup -f bicep/main.bicep -p bicep/main.parameters.example.json
```

**Done when:** the vault shows Succeeded and lists one policy per tier.

#### Step 4. Enrol VMs by tag

Tag VMs with `backup-tier` and run `scripts/Enable-VmBackupByTag.ps1` with `-WhatIf` first, so untagged VMs are listed rather than skipped silently. With Terraform, list VMs in `protected_vms` instead. Production applies go through the `terraform-deploy` workflow with stack `P08_BACKUP`, which applies only after a reviewer approves. Set up Site Recovery for gold and silver servers.

```powershell
./scripts/Enable-VmBackupByTag.ps1 -VaultResourceGroup rg-backup -VaultName rsv-contoso-backup -WhatIf
./scripts/Enable-VmBackupByTag.ps1 -VaultResourceGroup rg-backup -VaultName rsv-contoso-backup
```

**Done when:** `az backup item list` shows every tagged VM as protected.

#### Step 5. Test restores

Run `runbooks/restore-test.md` per tier into an isolated network, never over the source. `scripts/Start-RestoreTest.ps1` restores disks of the latest point to a scratch account. Run `runbooks/failover-test.md` for Site Recovery, `runbooks/m365-backup-restore.md` for a real Microsoft 365 item and `runbooks/datto-bcdr-notes.md` for the appliance. Record each test in `templates/restore-test-record.md`.

**Done when:** each tier has a recorded test with a measured RTO compared with its target.

#### Step 6. Run it as a control

Deploy the KQL in `queries/` to Log Analytics: `backup-failure-alert.kql` routed to on-call, plus `backup-failures.kql`, `unprotected-or-stopped.kql`, `rpo-breach.kql` and `asr-replication-health.kql`. Run the coverage report weekly, assign gaps, keep restore tests on the tier schedule and adjust tiers where measured results miss the target.

**Done when:** a test failure reaches on-call and the weekly coverage report has no unassigned findings.

<!-- rollout:end -->

## Verify

```bash
az backup vault show -g rg-backup -n rsv-contoso-backup --query properties.provisioningState
az backup policy list -g rg-backup -v rsv-contoso-backup --query '[].name'
az backup item list -g rg-backup -v rsv-contoso-backup --query '[].{name:name,state:properties.protectionState}'
```

Then run the KQL in `queries/` in the Log Analytics workspace, run a restore test with `runbooks/restore-test.md`, and fill in `templates/restore-test-record.md`. The measured RTO from that test is the number to compare with the tier target.

## Folder contents

| Path | What it is |
|---|---|
| `terraform/` | Terraform for the vault, tier policies and VM enrolment |
| `config/retention-tiers.json` | Synthetic tiers with RPO, RTO and retention |
| `data/` | Sample inventory and protected list |
| `scripts/validate-retention.py` | Tier checker, exit code 1 on contradictions |
| `scripts/backup-coverage.py` | Coverage report, exit code 1 on any finding |
| `scripts/Enable-VmBackupByTag.ps1` | Enable backup from a tier tag, supports `-WhatIf` |
| `scripts/Start-RestoreTest.ps1` | Restore disks of the latest point to a scratch account |
| `bicep/` | Vault, storage config, soft delete, tier policies, diagnostics |
| `queries/` | KQL for failures, stopped items, RPO breaches, replication, alert rule |
| `runbooks/` | Restore test, failover and failback, appliance, Microsoft 365 |
| `templates/` | Restore and failover test record |
| `docs/retention-tiers.md` | Tier table and the reasons for each layer |

## Design decisions

| Decision | Reason |
|---|---|
| Tiers define everything | One decision per asset sets policy, replication and test frequency, so the report stays short. |
| Policies are generated from a list | Adding a tier is one line, and the Bicep cannot drift from the tier file by accident when both are reviewed together. |
| Soft delete and geo redundant storage on | A stolen admin account or a regional outage should not delete the only copy. |
| Restore to scratch, never over the source | A failed test must not damage production. |
| Tag driven enrolment | New VMs are protected by tagging them, and untagged VMs are listed rather than skipped silently. |
| Coverage report checks restore tests | Backup success alone says nothing about whether recovery works. |
| Microsoft 365 handled as its own tier | Native retention is not a backup against a compromised admin or a late discovered deletion. |
| Test failover before any real failover | It proves the plan without touching production. |

## Checklist

- [ ] Every asset has an owner and a tier
- [ ] Vault storage redundancy set before first backup, soft delete on
- [ ] Backup admin roles separate from server admin roles
- [ ] Failed job alert tested and routed to on-call
- [ ] Coverage report run weekly and gaps assigned
- [ ] Restore tests run on the tier schedule and recorded
- [ ] Measured RTO and RPO compared with targets, tiers adjusted where they do not match
- [ ] Failover and failback documented and tested at least once per gold system
- [ ] Microsoft 365 backup tested with a real item restore

## Going further

- Add immutable vault settings and multi user authorisation for vault deletes.
- Add Azure Backup for Azure Files, managed disks and SQL in VMs with their own policies.
- Write the coverage report from the Azure Resource Graph and the vault instead of CSV files.
- Automate restore tests on a schedule for gold tier VMs and write results to a report.
- Add a Site Recovery recovery plan in code once the replication set up is standard.
- Feed test results into the audit evidence pack (see project 37).

Related lab [B05 Bank recovery exercise](../../labs#b05)

Related lab [I02 Ransomware recovery](../../labs#i02)
