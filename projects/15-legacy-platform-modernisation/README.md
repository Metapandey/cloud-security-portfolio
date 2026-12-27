# 15. Legacy platform modernisation

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 15: Legacy platform modernisation. Move old SQL, file, Linux and hosted workloads with checks and a rollback" width="100%"></p>

A repeatable way to move the old things nobody wants to touch onto supported platforms: SQL Server 2014 databases to SQL Server 2022, file servers to Azure Files, an Azure workload to a private cloud built as hub and spoke, and old Linux servers to AlmaLinux. Each move has a readiness check, a runbook, a cutover plan and a rollback.

All names, IDs, addresses and data in this folder are placeholders or synthetic (Contoso style names, addresses from the 192.0.2.0/24 documentation range and obvious dummy values). Nothing here comes from a real customer. The four Python checks were run on the sample data and all Python files were compiled with `py_compile`. The shell preflight passed `bash -n` and was run on the sample files. The Bicep, the T-SQL and the KQL were not compiled or run, because the Bicep compiler, SQL Server, Log Analytics, the Azure CLI and PowerShell were not available in the environment that built it. Test everything in a lab first and expect small fixes.

## Overview

Legacy platforms rarely fail on their own. They fail when a move breaks something nobody wrote down: a reporting tool with an old driver, an overnight SFTP job inside a SQL Agent step, a share with an ACL for a local group that does not exist anywhere else, a script with an address typed into it. The technical move is usually the easy part.

This project makes the unwritten parts visible before the window. Every workstream starts with an inventory and a checker that prints blockers, warnings and notes, then goes through a side by side move with the old system kept alive for a rollback window. The checks are small Python and shell tools that run on exports from your environment, so they work without access to the live systems.

### At a glance

| | |
|---|---|
| **Scenario** | You run databases, file servers, a hosted workload and Linux servers that are out of support or on the wrong platform, and each move touches clients, jobs and partners you do not fully know. |
| **Use it when** | You plan the moves as waves, and you need checks, a cutover plan with a rollback for every step, and evidence that it worked. |
| **Look elsewhere when** | You need a full server migration programme with dependency mapping and replication (project 05), only domain controllers (project 14), backup and recovery design (project 08), or a data platform rebuild instead of a database upgrade (project 03). |
| **You get** | Readiness checkers for SQL, client connections, file shares and cutover plans, a Linux preflight, T-SQL scripts, a Bicep template for Azure Files, KQL for after the cutover, six runbooks and a record template, all with synthetic data. |
| **Main tools** | SQL Server 2022, Azure Files, Bicep, T-SQL, KQL, Bash, Python, AlmaLinux |
| **Effort** | A day per workstream for the inventory and checks. The window for each move is hours. Allow a rollback window of at least two weeks. |

## Where it is used

- Finance firms with a SQL Server 2014 estate, reporting tools on old ODBC drivers and file transfers to and from partners
- Healthcare and legal practices with large file servers full of old folders, deep paths and local group permissions
- Manufacturing and hospitality sites that run old Linux servers for one application nobody wants to rebuild
- Media and technology companies that move a workload between platforms and need a cutover with a measured rollback

## My work on this

This folder is a generic rebuild. The real work covered:

- Databases from SQL Server 2014 to 2022 for a finance client, including reconnecting ODBC clients, restoring SFTP transfers and setting up an Azure VPN
- File servers moved to Azure Files
- An Azure workload moved to a private cloud with a hub and spoke network, with a cutover and a rollback
- Modernisation of AlmaLinux servers for a media and technology client

Not in this folder: any real server, database, share or partner names, the actual connection lists and job scripts, the VPN device configuration, the private cloud design for any customer, the replication tool settings, and any figures on duration or outcome. The sample output below belongs to the synthetic data.

## What it builds

- `sql_readiness.py`: checks a database inventory against SQL Server 2022 (removed features, CHECKDB age, CLR, linked servers, TDE, large databases) and exits 1 on blockers
- `connection_inventory.py`: finds clients with unsupported drivers, old server names, no owner, or encryption defaults that will fail, and says what to change
- `fileshare_check.py`: finds path and ACL blockers, suggests quota and tier per share and estimates the first copy time
- `cutover_plan.py`: checks a cutover plan for owners, verification, rollback, order and window, and prints the cost of a rollback at each step
- `almalinux-preflight.sh`: read only Linux check for the source OS, repositories, space and a confirmed backup
- T-SQL for inventory, side by side backup and restore, post-restore steps and comparison
- A Bicep template for a storage account and file share with a private endpoint option
- KQL for Azure Files errors and callers, SQL login failures and Linux service errors
- Six runbooks and a migration record

## Architecture

[![Database export and SQL target baseline feed Assess compatibility. Output and review paths show Migration notes and Blocking feature.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 15` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Validate application behavior and restore duration with a rehearsal.

### Reference design


```mermaid
flowchart LR
    subgraph Old[Old platforms]
      S14[SQL Server 2014]
      FS[File servers]
      AZ[Azure workload]
      C7[Old Linux servers]
    end
    subgraph New[New platforms]
      S22[SQL Server 2022<br/>DNS alias for clients]
      AF[Azure Files<br/>private endpoint]
      subgraph PC[Private cloud]
        HUB[Hub: firewall, DNS, VPN]
        SP[Workload spoke]
        HUB --- SP
      end
      AL[AlmaLinux]
    end
    CL[Clients, ODBC, SFTP jobs, users]
    S14 -->|backup, differential, log| S22
    FS -->|copy and deltas| AF
    AZ -->|replication and cutover| SP
    C7 -->|conversion or upgrade| AL
    CL --> S22
    CL --> AF
    CL --> HUB
    New --> LAW[(Log Analytics)]
```

## Cutover flow

```mermaid
flowchart TD
    A[Inventory and checks] -->|blockers| B[Fix and recheck]
    B --> A
    A -->|zero blockers| C[Wave plan and cutover plan JSON]
    C --> D[cutover_plan.py passes?]
    D -->|no| C
    D -->|yes| E[Go or no-go]
    E --> F[Sync and final delta]
    F --> G[Switch alias, DNS or routes]
    G --> H{Owner smoke test passes?}
    H -->|no| R[Rollback by step, old system still alive]
    H -->|yes| I[Rollback window]
    I --> J[Decommission old system, point of no return]
    R --> A
```

## Use

All checks run on the sample files with Python 3 and Bash. From the project folder:

```bash
python3 scripts/sql_readiness.py data/sql-databases.sample.csv config/sql-target.json
python3 scripts/connection_inventory.py data/connections.sample.csv config/sql-target.json
python3 scripts/fileshare_check.py data/shares.sample.csv config/files-target.json
python3 scripts/cutover_plan.py data/cutover-plan.sample.json
SNAPSHOT_DONE=yes scripts/almalinux-preflight.sh \
  --os-release data/os-release.centos7.sample --repos-dir data/yum.repos.d.sample --skip-disk
```

For a real environment, run `sql/00-inventory.sql` on the old SQL instance and copy the results into the CSV layout, export client connections the same way, and run `almalinux-preflight.sh` on each Linux host with no options. Then follow `runbooks/01-assess.md` and the runbook for each workstream.

Deploy the file share (lab or production):

```bash
az group create -n rg-files -l westeurope
az deployment group create -g rg-files -f bicep/azure-files.bicep -p bicep/main.parameters.example.json \
  -p privateEndpointSubnetId=<pe-subnet-id> filePrivateDnsZoneId=<privatelink-file-zone-id>
```

Replace the placeholder workspace ID first. With a subnet passed, public access is turned off and SMB uses Kerberos only. Without one (a lab), the account keeps its public endpoint, which is not a production setting.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 15: Assess every workstream, Clear blockers and plan, Build targets in a lab, Rehearse and go or no-go, Cut over by wave, Watch, then decommission" width="100%"></p>

#### Step 1. Assess every workstream

Follow `runbooks/01-assess.md`. Run `sql/00-inventory.sql` on the old SQL instance and copy the results into the CSV layout, export client connections the same way, and run `scripts/almalinux-preflight.sh` on each Linux host with no options. Then run the checkers on the exports.

```bash
python3 scripts/sql_readiness.py data/sql-databases.sample.csv config/sql-target.json
python3 scripts/connection_inventory.py data/connections.sample.csv config/sql-target.json
python3 scripts/fileshare_check.py data/shares.sample.csv config/files-target.json
```

**Done when:** each workstream has an inventory and a checker report with blockers and warnings.

#### Step 2. Clear blockers and plan

Clear the blockers and give every warning an owner and a date. Change clients to supported drivers and the DNS alias before the move. Group the work into waves, critical systems last, and write each wave in the layout of `data/cutover-plan.sample.json`.

```bash
python3 scripts/cutover_plan.py data/cutover-plan.sample.json
```

**Done when:** zero blockers and each plan shows an owner, a check and a rollback per step, the window fit and the point of no return.

#### Step 3. Build targets in a lab

Build the new SQL Server 2022 instance side by side (`runbooks/02-sql-2014-to-2022.md`), the hub and one spoke for the private cloud move (`runbooks/05-private-cloud-cutover.md`), and the file share from Bicep after replacing the placeholder workspace ID. Without a subnet the account keeps its public endpoint, which is a lab setting only.

```bash
az group create -n rg-files -l westeurope
az deployment group create -g rg-files -f bicep/azure-files.bicep -p bicep/main.parameters.example.json \
  -p privateEndpointSubnetId=<pe-subnet-id> filePrivateDnsZoneId=<privatelink-file-zone-id>
```

**Done when:** targets exist and the hub path is tested with the firewall rules you plan to keep.

#### Step 4. Rehearse and go or no-go

Run a test cutover per workstream: restore with `sql/01-backup-restore.sql` and compare with `sql/03-compare.sql` on both instances, copy shares per `runbooks/03-file-servers-to-azure-files.md`, and test Linux on a clone per `runbooks/06-almalinux.md`. Update the plan JSON with the measured times, rehearse the rollback and record go or no-go in `templates/migration-record.md`.

**Done when:** the rollback is rehearsed and timed, and the approval is recorded.

#### Step 5. Cut over by wave

Run each window step by step from the plan and the workstream runbook: final sync or log restore, then switch the alias, DNS or routes. Run `sql/02-post-restore.sql` and keep the old compatibility level. Restore SFTP flows and the VPN path with `runbooks/04-sftp-and-vpn.md`. If the owner smoke test fails, roll back by step while the old system is still alive.

**Done when:** every step has its verification recorded in `templates/migration-record.md`.

#### Step 6. Watch, then decommission

Use the KQL in `queries/` on the first days after each cutover: Azure Files errors and callers, SQL login failures and Linux service errors. Keep the old systems and Linux snapshots through the rollback window, which should be at least two weeks. Decommission only after it ends, since that is the named point of no return.

**Done when:** the rollback window has ended with no open issues and the old system is removed.

<!-- rollout:end -->

## Verify

The SQL check exits 1 with 2 blockers (a Stretch Database table and a stale CHECKDB on `Archive2015`), 4 warnings and 9 notes. The first lines:

```text
SQL readiness for SQL Server 2022 (4 databases)
BLOCKER  SQL14-A/Archive2015    Stretch Database: removed in SQL Server 2022, ...
BLOCKER  SQL14-A/Archive2015    last DBCC CHECKDB 41 days ago, run it and fix corruption first
WARN     SQL14-A/Portfolio      2 linked server(s), recreate and test the providers
...
2 blocker(s), 4 warning(s), 9 note(s)
```

The connection plan exits 1 with 3 blockers (the legacy native client driver, the oldest built-in `SQL Server` driver, and a client with no owner), 5 warnings and 1 note:

```text
BLOCKER  Legacy VB tool         no owner, find one before the old server is switched off
BLOCKER  Legacy VB tool         driver 'SQL Server' is not supported with SQL Server 2022, move to ODBC Driver 18 or MSOLEDBSQL
BLOCKER  Portfolio reporting    driver 'SQL Server Native Client 11.0' is not supported with SQL Server 2022, ...
```

The file share plan exits 1 with 2 blockers (local group ACLs on `Design`, a 2200 character path on `Legal archive`) and ends with `Total 7290 GB, about 48.6 hours of copying in sequence`.

The cutover plan exits 0 and shows each step with its minute and rollback cost. The last lines:

```text
INFO     S6                     done at minute 150, rollback from here 100 min
INFO     S7                     done at minute 165, point of no return
INFO     plan                   165 of 240 minutes used, 75 spare
```

The Linux preflight run with `SNAPSHOT_DONE=yes` exits 0 with 3 warnings (the end of life notice and two third party repositories). Without `SNAPSHOT_DONE=yes` it exits 1 with a blocker.

In a lab, also run `sql/03-compare.sql` on both instances, and use the KQL in `queries/` on the first days after each cutover.

## Folder contents

| Path | What it is |
|---|---|
| `config/` | Target settings for SQL and file shares |
| `data/` | Synthetic inventories, connections, shares, cutover plan, OS release and repository samples |
| `scripts/sql_readiness.py` | SQL 2014 to 2022 readiness, exit 1 on blockers |
| `scripts/connection_inventory.py` | Client driver and server name plan, exit 1 on blockers |
| `scripts/fileshare_check.py` | File share plan with quota, tier and time, exit 1 on blockers |
| `scripts/cutover_plan.py` | Cutover plan check, exit 1 on blockers |
| `scripts/almalinux-preflight.sh` | Read only Linux preflight, exit 1 on blockers |
| `scripts/modlib.py` | Shared helpers |
| `sql/` | Inventory, side by side restore, post-restore and comparison T-SQL |
| `bicep/` | Storage account and file share with private endpoint option |
| `queries/` | KQL for Azure Files, SQL logins and Linux errors |
| `runbooks/` | Assess, SQL, file servers, SFTP and VPN, private cloud cutover, AlmaLinux |
| `templates/migration-record.md` | Go or no-go and step record |

## Design decisions

| Decision | Reason |
|---|---|
| Side by side moves, not in place | The old system is the rollback, so most failures cost minutes. |
| A DNS alias for the database | Clients change once to the alias, and the cutover becomes a single DNS change. |
| Keep the old compatibility level first | Behaviour stays the same on day one. Raising it per database with Query Store shows regressions before users do. |
| Fix clients before the move | Driver and name changes can be tested against the old server, so the cutover has fewer unknowns. |
| Checkers exit 1 on blockers | The same tools can gate a change in a pipeline. |
| Every cutover step needs an owner, a check and a rollback | A step without those is the one that stalls the window. |
| The point of no return is named | It happens after the rollback window, not during the change. |
| Private endpoint only when a subnet is given | A lab deploys without extra network, and production turns public access off. |
| Preflight for Linux is read only | Operators see the plan and the blockers before any conversion tool runs. |

## Checklist

- [ ] Inventory for each workstream and zero blockers in each checker
- [ ] Every client, job and transfer has an owner
- [ ] Clients changed to supported drivers and the alias before the cutover
- [ ] TDE certificates, logins, linked servers and Agent jobs moved
- [ ] Shares have clean paths and domain based ACLs, quotas and tiers chosen
- [ ] Hub and spoke tested with the firewall rules you plan to keep
- [ ] Cutover plan passes `cutover_plan.py`, rollback rehearsed and timed
- [ ] SFTP flows tested with partners, host keys verified
- [ ] Snapshots confirmed before each Linux change
- [ ] Rollback window ended before any old system is removed

## Going further

- Run the checkers in a pipeline and fail a change record when a blocker exists.
- Add Azure File Sync for branch offices that need a local cache.
- Move the SFTP flows to Azure Storage SFTP with local users if the partners allow it.
- Build the cutover plan JSON from the replication tool's own test results.
- Combine with project 08 for the backup of the new platforms, and project 13 for right-sizing once the move settles.
