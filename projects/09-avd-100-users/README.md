# 09. Azure Virtual Desktop for 100+ users

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 09: Azure Virtual Desktop for 100+ users. A secure desktop for 100+ users without slow logons or day one lockouts" width="100%"></p>

A production Azure Virtual Desktop design for a few hundred users or fewer: pooled host pool, FSLogix profiles on Azure Files, Intune and Conditional Access, scaling plans for ramp-up, peak and off-peak, sizing and performance validation before go-live, and runbooks for day to day operation and disaster recovery.

All names, IDs and data in this folder are placeholders or synthetic. Nothing here comes from a real customer. The Bicep compiles in this repository's GitHub Actions, but it has not been deployed. The PowerShell script is parsed and linted in this repository's GitHub Actions, but has not been run against a live host pool. The sizing script was run, and the JSON files were parsed. The KQL was not run against a workspace, and some column names depend on the schema version, so check them with `getschema`. Test everything in a lab first and expect small API fixes. The Terraform version in `terraform/` passes `terraform fmt` and `terraform validate` in this repository's GitHub Actions workflow (see `docs/terraform-workflow.md` at the repository root), but has not been planned or applied.

## Overview

A desktop service for 100 or more people fails in predictable ways: logons are slow because the profile share is throttled, the pool is too small at 9am and too large at midnight, or a Conditional Access rule locks people out on day one. This project covers those points with a sizing script, a Bicep deployment for the pool and the profile storage, FSLogix settings, a report-only Conditional Access policy, KQL for logon time and failures, and a go-live checklist that makes the pilot measurable.

### At a glance

| | |
|---|---|
| **Scenario** | 100 or more people need a secure desktop from any device, and the first week must not be slow logons and lockouts. |
| **Use it when** | You move users off laptops with local data, give contractors controlled access, or need a desktop to reach a recovered application. |
| **Look elsewhere when** | Users need full offline working or heavy graphics on every seat, or a few people only need one web app (publish the app instead). |
| **You get** | A sizing script, Bicep for the host pool, scaling plan and profile share, FSLogix settings, a report-only Conditional Access policy, KQL and runbooks. |
| **Main tools** | Azure Virtual Desktop, FSLogix, Azure Files, Intune, Conditional Access, Bicep, KQL |
| **Effort** | A day to deploy, a week of pilot before go-live. |

## Where it is used

- Firms with 100 to a few hundred staff who need a secure desktop for remote and contract workers without shipping laptops
- Finance, banking and legal teams that must keep data off personal devices and show access controls to auditors
- Healthcare and education sites with shared or rotating staff who need the same desktop from any device
- Disaster recovery access to line of business systems, where the desktop is the way users reach the recovered application

## My work on this

This folder is a generic rebuild. The real work covered:

- Production Azure Virtual Desktop for 100+ users, using FSLogix on Azure Files with Intune and Conditional Access
- Scaling plans for ramp-up, peak and off-peak, and operating runbooks
- At an earlier employer, AVD for an enterprise client and for SAP and Tally disaster recovery
- Host pool sizing and performance validation before go-live

Not in this folder: the session host image and its build pipeline, the session host deployment itself (hosts join the pool with a registration token from your own process), the Intune policy exports, the spoke network and private DNS zone (the Bicep adds the storage private endpoint when you pass a subnet), customer applications, and any real sizing data. The Conditional Access policy is a starting point for report-only use.

## What it builds

- A host pool, desktop application group, workspace and role assignments in Bicep
- A scaling plan with weekday ramp-up, peak, ramp-down and off-peak, with start VM on connect
- A premium Azure Files share for FSLogix profiles, with Entra Kerberos authentication, share soft delete and a private endpoint for host access
- Diagnostics to Log Analytics for the pool and the workspace
- A sizing script for session hosts and the profile share
- An FSLogix configuration script and a folder redirections file
- A Conditional Access policy in Graph format, report-only, for the AVD and Windows Cloud Login apps
- KQL for connection failures, logon duration, concurrent sessions, scaling decisions, host health and profile errors
- Runbooks for go-live validation, operations and DR, and a validation record template

## Architecture

[![User concurrency and Host capacity feed Calculate peak load. Output and review paths show Host and IOPS budget and Logon surge.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 09` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Validate sizing with representative application and profile load.

### Reference design


```mermaid
flowchart LR
    U[Users] --> CA{Conditional Access<br/>MFA and compliant device}
    CA --> GW[AVD gateway and workspace]
    GW --> HP
    subgraph Spoke[Spoke virtual network]
      subgraph HP[Pooled host pool]
        S1[Session host 1]
        S2[Session host 2]
        S3[Session host n]
      end
      AF[(Azure Files premium<br/>FSLogix profiles)]
      PE[Private endpoint]
    end
    S1 --> PE
    S2 --> PE
    S3 --> PE
    PE --> AF
    SP[Scaling plan<br/>ramp-up, peak, off-peak] -->|start and stop| HP
    HP -->|Entra ID join and Intune| ENT[Entra ID and Intune]
    HP -.->|diagnostics| LAW[(Log Analytics)]
```

## Daily scaling profile

```mermaid
flowchart LR
    A[Off-peak<br/>minimum hosts] --> B[Ramp-up 07:00<br/>25 percent of hosts, breadth first]
    B --> C[Peak 09:00<br/>depth first, start on demand]
    C --> D[Ramp-down 17:30<br/>drain, stop at zero sessions]
    D --> A
```

## Deploy

Size the pool and check the output:

```bash
python3 scripts/size-host-pool.py config/workload-profile.json
```

With the sample file it prints 96 peak concurrent users, 32 sessions per host, 3 hosts for load, 4 hosts with one spare, a 1500 GiB profile share (10 GiB per user plus 25 percent growth), 4500 baseline IOPS and an estimated logon storm of 480 IOPS. Replace the sample numbers with pilot data. The users per vCPU values are planning starting points and the load test decides.

Deploy the pool and storage:

```bash
az group create -n rg-avd -l westeurope
az deployment group create -g rg-avd -f bicep/main.bicep \
  -p maxSessionLimit=32 profileShareGiB=1500 \
     privateEndpointSubnetId=<spoke-pe-subnet-id> filePrivateDnsZoneId=<privatelink-file-zone-id>
```

Replace the placeholder object IDs and workspace ID first. The share disables public and shared-key access. Provide a private endpoint subnet and configure private DNS before hosts connect. Without a private path the share stays unreachable. Then:

1. Build the session host image and add hosts to the pool with a registration token from your own process.
2. Prepare the profile share. The template gives the user group the Storage File Data SMB Share Contributor role. Three steps are left to an administrator: grant admin consent to the storage account's app registration in Entra ID, exclude that app from Conditional Access policies that require MFA, and set the folder permissions (NTFS) on the share so each user can open only their own profile folder. Until these are done, users cannot sign in, because the FSLogix settings refuse a temporary profile.
3. Copy `fslogix/redirections.xml` to a folder on the image. Run `fslogix/Set-FslogixConfig.ps1 -WhatIf` with `-RedirectionsFolder` set to that folder, then without `-WhatIf`, or push the same values from Intune. Restart the host.
4. Create the Conditional Access policy in report-only mode with Microsoft Graph, using the JSON file after replacing the group IDs.
5. Run the pilot and `runbooks/go-live-validation.md`.

### Deploy with Terraform

Same host pool, scaling plan, profile share and diagnostics as the Bicep. It looks up the Azure Virtual Desktop service principal with the `azuread` provider, so the identity running it needs to read service principals in Entra ID.

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars   # fill in real values, never commit this file
terraform init
terraform plan -out tfplan
terraform apply tfplan
```

Through GitHub Actions: run the `terraform-deploy` workflow with stack `P09_AVD`. It plans with OIDC and remote state, checks the plan against the project 11 policy rules, and applies the saved plan only after a reviewer approves. The repository CI runs `terraform fmt` and `terraform validate` on this stack on every change. See `docs/terraform-workflow.md` at the repository root.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 09: Size from real data, Deploy pool and storage, Prepare hosts and access, Run a measured pilot, Enforce and go live, Operate and test DR" width="100%"></p>

#### Step 1. Size from real data

Replace the sample numbers in `config/workload-profile.json` with data from the customer's own pilot users: user count, peak concurrency, workload, profile size and logon rate. The script gives host count with a spare, profile share size and IOPS. The users per vCPU values are starting points and the load test decides.

```bash
python3 scripts/size-host-pool.py config/workload-profile.json
```

**Done when:** host count and share size come from pilot data and the share covers the logon storm IOPS.

#### Step 2. Deploy pool and storage

Replace the placeholder object IDs and workspace ID, then deploy `bicep/main.bicep` (or `terraform/`) with the sized values. Pass the private endpoint subnet and DNS zone so the storage account turns off public access, which is the production setting.

```bash
az group create -n rg-avd -l westeurope
az deployment group create -g rg-avd -f bicep/main.bicep \
  -p maxSessionLimit=32 profileShareGiB=1500 \
     privateEndpointSubnetId=<spoke-pe-subnet-id> filePrivateDnsZoneId=<privatelink-file-zone-id>
```

**Done when:** the Verify commands show the pool type, session limit, scaling schedule and share quota.

#### Step 3. Prepare hosts and access

Build the session host image and add hosts with a registration token from your own process. Finish the profile share (admin consent, MFA exclusion for the storage app and folder permissions, see Deploy), then run `fslogix/Set-FslogixConfig.ps1 -WhatIf` on the image, then without it, or push the same values from Intune. Create `conditional-access/avd-require-mfa-compliant.json` in report-only mode with Microsoft Graph after replacing the group IDs, keeping the break glass group excluded. `docs/intune-and-access.md` lists the Intune policy areas.

**Done when:** a pilot user signs in and a VHDX appears in the profile share.

#### Step 4. Run a measured pilot

Follow `runbooks/go-live-validation.md`: 10 percent of users across every role for at least a working week. Measure logon P50 and P95 with `queries/logon-duration.kql`, host CPU and profile share throttling, then run a logon storm load test, including one with a host switched off. Record results in `templates/performance-validation-record.md`.

**Done when:** every check is inside target, or each miss is accepted in writing by the owner.

#### Step 5. Enforce and go live

After a week in report-only, review the sign-in logs for users who would have been blocked. Add the browser only policy for unmanaged devices, then switch to enforced for a pilot group and then everyone. Production infrastructure changes go through the `terraform-deploy` workflow with stack `P09_AVD`, which applies only after a reviewer approves. Keep the previous access method for at least two weeks as rollback.

**Done when:** Conditional Access is enforced for all users and support runbooks are with the service desk.

#### Step 6. Operate and test DR

Use `runbooks/operations.md`: check `queries/unhealthy-session-hosts.kql`, `queries/connection-failures.kql` and `queries/scaling-actions.kql` daily, and follow the image update and host replacement steps monthly or on a critical patch. Run the twice-yearly test in `runbooks/dr-for-line-of-business-apps.md` and compare times with the tier RTO.

**Done when:** daily checks are clean or ticketed and a DR test is recorded against the RTO.

<!-- rollout:end -->

## Verify

```bash
az desktopvirtualization hostpool show -g rg-avd -n contoso-avd-hp --query "{type:hostPoolType,limit:maxSessionLimit}"
az desktopvirtualization scaling-plan show -g rg-avd -n contoso-avd-sp --query "schedules[0].name"
az storage share-rm show --storage-account contosoavdfsl --name profiles --query quota
```

Then sign in as a pilot user, check a VHDX appears in the profile share, run the KQL in `queries/`, and fill in `templates/performance-validation-record.md`.

## Folder contents

| Path | What it is |
|---|---|
| `terraform/` | Terraform for the host pool, scaling plan, profile share and diagnostics |
| `config/workload-profile.json` | Synthetic sizing input |
| `scripts/size-host-pool.py` | Host count and profile share estimate |
| `bicep/main.bicep` | Host pool, app group, workspace, scaling plan, profile storage, diagnostics |
| `fslogix/` | Configuration script and redirections file |
| `conditional-access/` | Report-only policy in Graph format |
| `queries/` | KQL for failures, logon time, sessions, scaling, host health, profile errors |
| `runbooks/` | Go-live validation, operations, DR for line of business apps |
| `templates/` | Performance validation record |
| `docs/intune-and-access.md` | Intune policy areas and the Conditional Access rollout steps |

## Design decisions

| Decision | Reason |
|---|---|
| Pooled hosts with depth first at peak | Fewer hosts stay on, and the scaling plan stops empty ones. Breadth first during ramp-up spreads the morning logon load. |
| Premium Azure Files for profiles | Logon time depends on profile disk latency, and premium shares give steady IOPS. |
| Entra ID joined hosts with Entra Kerberos for the share | No domain controllers are needed for the desktop service. |
| Start VM on connect plus a scaling plan | Hosts start for the first user of the day and power down without manual work. |
| Redirections file for caches | Keeps the profile disk small and logon fast. |
| Conditional Access starts in report-only | The sign in logs show who would be blocked before anyone is locked out. A break glass group is excluded. |
| Unmanaged devices get a browser only policy | Personal devices stay useful without allowing data to land on them. |
| Share size tied to user count and growth | A full or throttled share is the most common cause of slow logons. |
| Performance validation is a gate | Go-live depends on measured logon time and load results, not on a feeling. |

## Checklist

- [ ] Sizing done from pilot data, not only the sample numbers
- [ ] Profile share sized with growth and checked against logon storm IOPS
- [ ] Private endpoint and DNS in place for the storage account
- [ ] Break glass group excluded from the Conditional Access policy
- [ ] Policy ran in report-only for a week and the results were reviewed
- [ ] Scaling plan checked against real arrival times
- [ ] Load test run, including one host down
- [ ] Image update and host replacement runbook rehearsed
- [ ] DR test done for the line of business application desktop

## Going further

- Add session host deployment in code with a custom image and a registration token stored in a vault.
- Add RDP Shortpath and measure the effect on latency.
- Add Defender for Endpoint onboarding to the image (see project 32).
- Add network segmentation and egress controls for the host subnets (see project 43).
- Add cost reports per host pool using tags (see project 13).
- Add a second region host pool with a replicated profile share for regional outages.
