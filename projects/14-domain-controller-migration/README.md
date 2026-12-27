# 14. Domain controller migration

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 14: Domain controller migration. Replace old domain controllers with Server 2022 and 2025 without an outage" width="100%"></p>

A safe, repeatable way to replace old Active Directory domain controllers (Windows Server 2008 and 2012 era) with Windows Server 2022 and 2025, without an outage: readiness checks, SYSVOL migration, role and service moves, a rollback for every stage, and a record of what happened.

All names, IDs, addresses and data in this folder are placeholders or synthetic (Contoso, addresses from the 192.0.2.0/24 documentation range). Nothing here comes from a real customer. The three Python checks were run on the sample data, all four Python files were compiled with `py_compile`, and the JSON was parsed. PowerShell, the Azure CLI, Terraform and Bicep were not available in the environment that built it, so the three PowerShell scripts and the KQL queries were written and read through but not compiled, linted or run. Test everything in a lab forest first and expect small fixes. Nothing here has been run against a real directory.

## Overview

A domain controller is the one server type that almost every other system depends on without anyone writing it down. Applications have its name typed into a config file, appliances use its address for LDAP, DHCP hands its address to every laptop, and the time of the whole domain hangs from one of them. Old ones are also the servers most likely to be out of support, still replicating SYSVOL with a retired protocol, and holding all five single-master roles on one box nobody dares touch.

This project treats the migration as a sequence of small, checked, reversible moves. First measure: an inventory of every DC, its OS, roles, replication health and the services that share the box, checked against a target. Then clear the blockers, migrate SYSVOL from FRS to DFSR, promote new DCs beside the old ones, transfer the FSMO roles, move DNS, DHCP, time and Group Policy, and chase down every hard coded reference with an owner. Old DCs stay running through a rollback window. Only then are they demoted. After every stage a check proves the state, and a rollback table says how to go back.

### At a glance

| | |
|---|---|
| **Scenario** | One or more domains still run on Windows Server 2008, 2012 or 2012 R2 domain controllers. You must move to 2022 or 2025 without breaking sign-in, DNS, DHCP or the applications that quietly depend on them. |
| **Use it when** | You replace domain controllers in an existing forest (in place of upgrading the OS on the same server), and you need a plan, gates and evidence for the change board. |
| **Look elsewhere when** | You are moving to Microsoft Entra ID only and retiring Active Directory (see project 21 for application and SSO moves and project 17 for the identity model), you move tenants or mail (project 31), or you only need to host a DC in Azure for a lift and shift (project 05). |
| **You get** | A readiness checker, a post-cutover checker, a dependency report, three PowerShell scripts, five runbooks, KQL for old-DC traffic and replication health, a change plan and a cutover record template, with synthetic data. |
| **Main tools** | Active Directory, DFSR, dcdiag and repadmin, PowerShell, KQL (Log Analytics), Python |
| **Effort** | A day for the inventory and the dependency list in a small forest. The cutover itself takes hours. Allow a rollback window of two weeks or more before demotion. |

## Where it is used

- Banking and finance firms that must retire unsupported operating systems on identity servers and show the change board a tested rollback
- Healthcare and legal practices that run on small forests with one or two old DCs and a long list of undocumented dependencies
- Manufacturing and hospitality sites where branch DCs keep local sign-in and DHCP working when the link to head office is down
- Education organisations with many years of accumulated Group Policy and applications that still bind to a named DC

## My work on this

This folder is a generic rebuild. The real work covered:

- Migrating domain controllers from Windows Server 2008 and 2012 to Windows Server 2022 and 2025
- Replication checks before and after each stage
- Moving the FSMO roles
- Moving DNS, DHCP and Group Policy
- Testing the rollback before the cutover

Not in this folder: the real forests, server names, addresses and sites, the application dependency lists, the Group Policy objects, DHCP scopes and DNS zones, a lab build of the domain (create one with the OS versions you need), and any figures on duration or outcome.

## What it builds

- A target file with the domain, minimum OS, planned DCs per site, the FSMO plan and the DHCP target
- `dc_readiness.py`: checks an inventory against the target and prints blockers, warnings and the FSMO plan
- `post_cutover_check.py`: proves the roles are where the plan says and flags old DCs that still hold anything
- `dependency_report.py`: groups hard coded references (names and addresses) by the old DC they point at, and flags rows with no owner
- `Get-DcInventory.ps1`: exports the inventory CSV from a real forest, read only
- `Move-FsmoRoles.ps1`: transfers the five roles with a `-WhatIf` dry run, never seizes
- `Update-DnsClientServers.ps1`: swaps old DNS addresses for new ones on member servers, with `-WhatIf`
- KQL for traffic still landing on old DCs, NTLM clients, replication and SYSVOL health, and unsigned LDAP binds
- Five runbooks (prepare, SYSVOL to DFSR, cutover, decommission, rollback), a change plan and a cutover record

## Architecture

[![Controller inventory and Target requirements feed Assess readiness. Output and review paths show Role transfer plan and Blocking dependency.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 14` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Capture a current replication check before moving operations roles.

### Reference design


```mermaid
flowchart LR
    subgraph Before[Before]
      O1[DC-OLD01<br/>2008 R2<br/>Schema, Domain naming]
      O2[DC-OLD02<br/>2012<br/>PDC, RID, Infra, DHCP]
      O3[DC-OLD03 branch<br/>2012 R2]
    end
    subgraph After[After]
      N1[DC-NEW01<br/>2025<br/>Schema, Domain naming, PDC]
      N2[DC-NEW02<br/>2022<br/>RID, Infra]
      N3[DC-NEW03 branch<br/>2022]
      DH[SRV-DHCP01<br/>member server]
    end
    CL[Clients and servers<br/>DNS, Kerberos, LDAP]
    APPS[Applications and appliances]
    LAW[(Log Analytics)]
    O1 -. roles transferred .-> N1
    O2 -. roles transferred .-> N2
    O2 -. scopes exported .-> DH
    O3 -. replaced .-> N3
    CL --> N1
    CL --> N2
    CL --> N3
    APPS --> N1
    N1 --> LAW
    N2 --> LAW
    O1 --> LAW
```

## Migration flow

```mermaid
flowchart TD
    A[Inventory and readiness check] -->|blockers| B[Fix replication, health, ownership]
    B --> A
    A -->|zero blockers| C{SYSVOL on FRS?}
    C -->|yes| D[Migrate to DFSR, three states]
    C -->|no| E[Promote new DCs]
    D --> E
    E --> F[Transfer FSMO roles]
    F --> G[Move DNS, DHCP, time, GPO]
    G --> H[Fix dependencies with owners]
    H --> I{Old DC traffic near zero for a week?}
    I -->|no| H
    I -->|yes| J[Rollback window]
    J --> K[Scream test, then demote old DCs]
    K --> L[Post-cutover check and record]
    F -. problem .-> R[Transfer roles back]
    G -. problem .-> R2[Revert DNS and DHCP settings]
    E -. problem .-> R3[Demote the new DC]
```

## Use

The checks run anywhere with Python 3. From the project folder:

```bash
python3 scripts/dc_readiness.py data/dc-inventory.before.sample.csv config/target.json 2026-11-29T06:00:00Z
python3 scripts/dependency_report.py data/dependencies.sample.csv data/dc-inventory.before.sample.csv
python3 scripts/post_cutover_check.py data/dc-inventory.after.sample.csv config/target.json 2026-12-12T06:00:00Z
```

To use it on a real (lab first) forest, in an elevated PowerShell session on a management server with RSAT:

```powershell
./scripts/Get-DcInventory.ps1 -OutFile dc-inventory.csv
```

Then run `dc_readiness.py` on that file with your own `config/target.json`, and follow `runbooks/01-prepare.md` to `runbooks/04-decommission.md`. The role transfer and the DNS client change both support a dry run:

```powershell
./scripts/Move-FsmoRoles.ps1 -TargetFile config/target.json -WhatIf
./scripts/Update-DnsClientServers.ps1 -OldAddress 192.0.2.11 -NewAddress 192.0.2.21 -WhatIf
```

The last argument of the Python commands fixes the clock so the output repeats. Use the current UTC time in real use.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 14: Inventory and readiness, Prepare and back up, Migrate SYSVOL to DFSR, Promote and move roles, Verify and hold rollback, Decommission old DCs" width="100%"></p>

#### Step 1. Inventory and readiness

Set the domain, target OS, planned DCs and FSMO plan in `config/target.json`. Export the forest read only from a management server with RSAT and run the readiness check, using the current UTC time as the last argument. Follow `runbooks/01-prepare.md`.

```powershell
./scripts/Get-DcInventory.ps1 -OutFile dc-inventory.csv
```

```bash
python3 scripts/dc_readiness.py dc-inventory.csv config/target.json <now>
```

**Done when:** every DC is in the readiness report and the FSMO plan is printed.

#### Step 2. Prepare and back up

Fill a copy of `data/dependencies.sample.csv` from DHCP options, static DNS, app configs, firewall rules and the KQL in `queries/`, then run `scripts/dependency_report.py`. Check forest health with `docs/command-reference.md`, take system state, GPO and DHCP backups and prove one restore in a lab. Agree the rollback window and `templates/change-plan.md` with the owners.

**Done when:** zero blockers, an owner on every dependency row and an approved change record.

#### Step 3. Migrate SYSVOL to DFSR

If SYSVOL still uses FRS, follow `runbooks/02-sysvol-frs-to-dfsr.md` on the PDC emulator, waiting for every DC to reach each state before the next. The last step cannot be rolled back without a restore.

```text
dfsrmig /setglobalstate 1
dfsrmig /setglobalstate 2
dfsrmig /setglobalstate 3
```

**Done when:** `dfsrmig /getglobalstate` returns `Eliminated` and `dc_readiness.py` no longer reports the FRS blocker.

#### Step 4. Promote and move roles

Follow `runbooks/03-cutover.md`: promote the new DCs as global catalog and DNS servers, then transfer the five roles with a dry run first. It transfers, never seizes. Move DNS clients the same way, then DHCP, time and Group Policy, one thing at a time.

```powershell
./scripts/Move-FsmoRoles.ps1 -TargetFile config/target.json -WhatIf
./scripts/Update-DnsClientServers.ps1 -OldAddress 192.0.2.11 -NewAddress 192.0.2.21 -WhatIf
```

**Done when:** `netdom query fsmo` shows all five roles on the planned DCs.

#### Step 5. Verify and hold rollback

Run the post-cutover check on a fresh inventory and the health commands in `docs/command-reference.md`, keeping the output in `templates/cutover-record.md`. Run the KQL in `queries/` each day of the rollback window and close each dependency with its owner. Rehearse the rollback rows in `runbooks/05-rollback.md` and record the time.

```bash
python3 scripts/post_cutover_check.py dc-inventory.csv config/target.json <now>
```

**Done when:** zero blockers and authentication traffic on the old DCs near zero for at least one week.

#### Step 6. Decommission old DCs

After the rollback window, follow `runbooks/04-decommission.md`: final system state backup, a scream test where risk allows, then demote with `Uninstall-ADDSDomainController`, not by deleting the VM. Remove the old DC from backup, monitoring, firewall, DNS and DHCP settings. Plan any functional level change as its own change.

**Done when:** old DCs are demoted cleanly, metadata is checked and the cutover record is filed.

<!-- rollout:end -->

## Verify

The readiness check on the sample inventory exits 1 with five blockers (three FRS, plus failing replication on the branch DC) and prints the FSMO plan:

```text
DC readiness for contoso.local (3 DCs)
--------------------------------------
BLOCKER  DC-OLD01   SYSVOL still replicates with FRS, migrate to DFSR before adding new DCs
BLOCKER  DC-OLD02   SYSVOL still replicates with FRS, migrate to DFSR before adding new DCs
BLOCKER  DC-OLD03   SYSVOL still replicates with FRS, migrate to DFSR before adding new DCs
BLOCKER  DC-OLD03   3 replication failure(s), fix before any change
BLOCKER  DC-OLD03   last successful replication 73 hours ago, limit is 24
WARN     DC-OLD01   Windows Server 2008 R2 is out of vendor support, migrate before anything else
WARN     DC-OLD02   Windows Server 2012 is out of vendor support, migrate before anything else
WARN     DC-OLD02   DHCP runs on this DC, export scopes and move to SRV-DHCP01
WARN     DC-OLD03   Windows Server 2012 R2 is out of vendor support, migrate before anything else
WARN     DC-OLD03   also hosts: Print server, move it before demotion
INFO     DC-OLD01   Windows Server 2008 R2 is below the target OS 2022, plan to demote
INFO     DC-OLD01   holds Schema master, Domain naming master
INFO     DC-OLD02   Windows Server 2012 is below the target OS 2022, plan to demote
INFO     DC-OLD02   holds PDC emulator, RID master, Infrastructure master
INFO     DC-OLD03   Windows Server 2012 R2 is below the target OS 2022, plan to demote

5 blocker(s), 5 warning(s), 5 note(s)

FSMO plan
  Schema master          DC-OLD01 -> DC-NEW01
  Domain naming master   DC-OLD01 -> DC-NEW01
  PDC emulator           DC-OLD02 -> DC-NEW01
  RID master             DC-OLD02 -> DC-NEW02
  Infrastructure master  DC-OLD02 -> DC-NEW02
```

The dependency report exits 1 because one row has no owner. It lists 4 dependencies for DC-OLD01, 3 for DC-OLD02 and 2 for DC-OLD03, then ends with `8 dependencies, 1 problem(s)` and `PROBLEM Backup agent job: no owner, find one before the DC is demoted`. Rows that name two DCs, such as the DHCP scope option, appear under each.

The post-cutover check on the "after" sample exits 0. The branch DC on the old OS is kept for the rollback window with no roles, so it is a warning rather than a blocker:

```text
Post-cutover check for contoso.local
------------------------------------
WARN     DC-OLD03   Windows Server 2012 R2 kept for the rollback window with no roles, demote when the window ends
INFO     forest     oldest DC is 2012, leave the functional level where it is

0 blocker(s), 1 warning(s), 1 note(s)
```

In a lab forest, also run the commands in `docs/command-reference.md` after each stage (replication summary, `dcdiag`, FSMO holders, `dfsrmig`) and keep the output in the cutover record. Run the KQL in `queries/` each day of the rollback window. The line in `old-dc-authentication-traffic.kql` should fall toward zero.

## Folder contents

| Path | What it is |
|---|---|
| `config/target.json` | Domain, target OS, planned DCs, FSMO plan, DHCP target |
| `data/dc-inventory.before.sample.csv` | Synthetic inventory with the problems the checker looks for |
| `data/dc-inventory.after.sample.csv` | Synthetic inventory after the cutover |
| `data/dependencies.sample.csv` | Synthetic list of things that point at old DCs |
| `scripts/dc_readiness.py` | Readiness check and FSMO plan, exit 1 on blockers |
| `scripts/post_cutover_check.py` | Post-cutover check, exit 1 on blockers |
| `scripts/dependency_report.py` | Dependencies grouped by old DC, exit 1 on missing owners |
| `scripts/dclib.py` | Shared helpers for the Python tools |
| `scripts/Get-DcInventory.ps1` | Read only export of a real forest into the CSV layout |
| `scripts/Move-FsmoRoles.ps1` | Transfer the five FSMO roles, supports `-WhatIf` |
| `scripts/Update-DnsClientServers.ps1` | Replace old DNS addresses on a member server, supports `-WhatIf` |
| `queries/` | KQL for old DC traffic, NTLM clients, replication and SYSVOL health, unsigned LDAP |
| `runbooks/` | Prepare, SYSVOL to DFSR, cutover, decommission, rollback |
| `templates/` | Change plan and cutover record |
| `docs/command-reference.md` | Health checks and the result to expect from each |

## Design decisions

| Decision | Reason |
|---|---|
| Replace DCs, do not upgrade them in place | A new server on a clean image has no years of drift, and the old one stays as the rollback. |
| Gates before moves | Replication problems copy themselves onto new DCs, so the checker stops the work while any exist. |
| SYSVOL to DFSR comes first | Newer DC versions do not support FRS, and the last step cannot be undone without a restore. |
| Transfer roles, never seize | A transfer can be reversed while both DCs are alive. Seizing is only for a lost DC, and that DC never returns. |
| Keep the old DCs through a rollback window | Most rollbacks become a transfer back, not a restore. |
| Scream test before demotion | Switching a DC off is easier to undo than a demotion. |
| Dependencies need owners | A reference nobody owns is the one that breaks on the day the DC goes. |
| DHCP moves to a member server | DHCP does not need a DC, and removing it makes the next migration smaller. |
| Dry run on every script that changes state | The operator sees the plan before the change. |
| Functional level raised as its own change | It is a separate decision with its own rollback note, not a side effect of the migration. |

## Checklist

- [ ] Inventory complete and every DC in the readiness report
- [ ] Zero blockers, warnings owned and dated
- [ ] System state and GPO backups taken, one restore proven in a lab
- [ ] SYSVOL on DFSR (`Eliminated`)
- [ ] New DCs in every site, global catalog and DNS enabled
- [ ] Five FSMO roles on the planned DCs, new PDC emulator on a reliable time source
- [ ] DNS, DHCP scopes, forwarders and static clients moved
- [ ] Every dependency closed by its owner
- [ ] Old DC traffic near zero for a week
- [ ] Rollback rehearsed and the time recorded
- [ ] Old DCs demoted cleanly, metadata checked, backup and monitoring entries removed
- [ ] Cutover record filed

## Going further

- Build the lab forest with Terraform or Bicep (two old-OS DCs, two new ones) so the runbooks can be rehearsed on every release.
- Feed the daily KQL results into a workbook that the change board can read.
- Add LDAPS certificate rollout and LDAP signing enforcement as their own change once the unsigned bind list is empty.
- Combine with project 17 to design the identity model that comes after the migration, and with project 33 to send the DC security logs to Sentinel.
- Move on to project 15 for legacy platform modernisation beyond identity.
