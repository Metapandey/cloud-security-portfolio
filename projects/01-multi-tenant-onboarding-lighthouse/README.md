# 01. Multi-tenant onboarding with Azure Lighthouse

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 01: Multi-tenant onboarding with Azure Lighthouse. Delegated, least-privilege access to many tenants without shared logins" width="100%"></p>

A repeatable way for a managed services provider to get delegated, least-privilege access to many customer tenants without sharing credentials or creating guest accounts. Standing access is read-only, and change access is just-in-time with MFA and approval.

All IDs and names in this folder are placeholders or synthetic, and the customer names are Microsoft sample names. Nothing here comes from a real customer. The Bicep compiler and the Azure CLI were not available in the environment that built it, so the Bicep was written and read through but not compiled or deployed. The Python delegation check was run against the sample data and the JSON files were parsed. The Terraform version in `terraform/` passes `terraform fmt` and `terraform validate` in this repository's GitHub Actions workflow (see `docs/terraform-workflow.md` at the repository root), but has not been planned or applied.

## Overview

A managed services provider runs many customer tenants. Logging in to each one with separate accounts, or sharing admin credentials, does not scale and is hard to audit. Azure Lighthouse lets the provider manage customer subscriptions from its own tenant, with access that the customer approves, limits to specific roles and can remove at any time. This project turns that into one standard onboarding step and a check that proves every customer is still onboarded correctly.

### At a glance

| | |
|---|---|
| **Scenario** | You manage Azure for several customers or business units and need one secure way in, without guest accounts or shared passwords. |
| **Use it when** | You onboard a new customer, take over an acquired tenant, or replace per-tenant admin accounts with delegated access. |
| **Look elsewhere when** | You need Microsoft 365 admin access (use GDAP in Partner Center) or you only manage one tenant (use PIM directly, see project 19). |
| **You get** | A Lighthouse offer in Bicep, a read-only and a just-in-time parameter set, and a script that finds missing or unexpected delegations. |
| **Main tools** | Azure Lighthouse, Entra ID groups, Bicep, Azure CLI, Python |
| **Effort** | About an hour per customer once the provider groups exist. |

## Where it is used

- Managed services providers onboarding new customers onto one operating model
- Central IT teams that manage several tenants after acquisitions or across business units
- Regulated customers (banking, finance, healthcare, legal, hospitality) who need access that is delegated, least-privilege and auditable
- Partners who need to monitor and secure customer subscriptions without guest accounts

## My work on this

This folder is a generic rebuild of the delegation step. The real engagements it comes from covered more:

- Planned the cloud architecture for 80+ customers and onboarded 50+ of them onto one managed platform
- Onboarded each customer with the same pattern: Azure Lighthouse and GDAP delegation, standard landing zone, identity and network design, security baselines and monitoring
- Automated tenant onboarding, GDAP consent and daily identity and device change reporting with PowerShell, Microsoft Graph, Logic Apps and Azure Automation
- Built the deployments as code with Terraform, Bicep and Azure DevOps, which cut deployment time by about 60%, and reduced onboarding and admin effort by about 30%

Not in this folder: the GDAP consent automation, the daily reporting and the landing zone. See project 04 for the landing zone.

## What it builds

- One standard offer in code (`main.bicep`) that delegates a customer subscription to the provider tenant.
- Provider Entra groups mapped to built-in roles, so access follows group membership and not individual users.
- Two parameter sets:
  - `main.parameters.example.json`: read-only (Monitoring Reader, Security Reader, Reader). Start every customer here.
  - `main.parameters.elevated.example.json`: read-only standing access, plus Contributor as an eligible role that an engineer activates for up to 8 hours with MFA and approval from a separate group.
- `scripts/check-delegations.py`: compares the customer list with what the provider tenant can actually see.

## Architecture

[![Customer register and Azure account export feed Match subscriptions. Output and review paths show Delegation record and Missing or unlisted.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 01` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Verify the provider tenant before treating a subscription as managed.

### Reference design


```mermaid
flowchart LR
    subgraph Provider[Provider tenant]
      G1[Monitoring Readers group]
      G2[Security Readers group]
      G3[Engineers group<br/>eligible Contributor]
      AP[Change Approvers group]
      OPS[Central monitoring,<br/>Defender and Policy views]
    end
    subgraph C1[Customer A tenant]
      S1[Subscription]
    end
    subgraph C2[Customer B tenant]
      S2[Subscription]
    end
    G1 -->|standing read| S1
    G2 -->|standing read| S1
    G1 -->|standing read| S2
    G2 -->|standing read| S2
    G3 -.->|activate with MFA<br/>and approval, max 8h| S2
    AP -.->|approves| G3
    S1 --> OPS
    S2 --> OPS
```

## How onboarding works

```mermaid
sequenceDiagram
    participant P as Provider
    participant C as Customer owner
    participant A as Azure
    P->>P: Create groups, fill in parameter file
    P->>C: Send template and the access it grants
    C->>C: Approve the roles in writing
    C->>A: Deploy main.bicep at subscription scope
    A-->>C: Offer shown under Service providers
    A-->>P: Subscription shown under My customers
    P->>P: Run check-delegations.py, add to monitoring
```

## Deploy

1. In the provider tenant, create the Entra groups and note their object IDs. Groups, not users, so joiners and leavers never need a customer change.
2. Copy the read-only parameter file and fill in the provider tenant ID and group IDs. Use the elevated file only when the customer has agreed to just-in-time change access.
3. An Owner of the customer subscription deploys it:

```bash
az login --tenant <customer-tenant-id>
az account set --subscription <customer-subscription-id>
az deployment sub create \
  --location westeurope \
  --template-file main.bicep \
  --parameters @main.parameters.json
```

### Deploy with Terraform

Same offer as the Bicep: standing read-only roles plus optional just-in-time Contributor. Run it as an Owner of the customer subscription.

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars   # fill in real values, never commit this file
terraform init
terraform workspace select -or-create contoso   # one workspace for each customer, so each keeps its own state
terraform plan -out tfplan
terraform apply tfplan
```

Through GitHub Actions: run the `terraform-deploy` workflow with stack `P01_LIGHTHOUSE` and the customer name, for example `CONTOSO`. It plans with OIDC and remote state, checks the plan against the project 11 policy rules, and applies the saved plan only after a reviewer approves. The repository CI runs `terraform fmt` and `terraform validate` on this stack on every change. See `docs/terraform-workflow.md` at the repository root.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 01: Assess the tenants, Prepare provider groups, Deploy to a lab tenant, Verify the delegation, Roll out per customer, Operate the access" width="100%"></p>

#### Step 1. Assess the tenants

List every customer subscription you will manage and record it in a copy of `data/expected-customers.csv`, with the offer each one gets (`baseline` or `elevated`). Send the customer owner the template and the access it grants, and get the roles approved in writing. Start every customer on the read-only offer; just-in-time change access is a separate, reviewed request.

**Done when:** every customer has a row in the CSV and a written approval of the roles.

#### Step 2. Prepare provider groups

In the provider tenant, create the Entra groups (monitoring readers, security readers, engineers, change approvers), give each a named owner and note the object IDs. Engineers and approvers must be separate groups so nobody approves their own access. Copy `main.parameters.example.json` to `main.parameters.json` and fill in the provider tenant ID and group IDs. Use `main.parameters.elevated.example.json` only where the customer agreed to just-in-time Contributor. For Terraform, fill in `terraform/terraform.tfvars` from the example and never commit it.

**Done when:** the groups exist with owners and the parameter file has no placeholders left.

#### Step 3. Deploy to a lab tenant

Prove the offer in a lab or test subscription before any customer sees it. The Bicep in this folder was written but not compiled, so expect small fixes on the first run. An Owner of the subscription deploys it:

```bash
az login --tenant <customer-tenant-id>
az account set --subscription <customer-subscription-id>
az deployment sub create \
  --location westeurope \
  --template-file main.bicep \
  --parameters @main.parameters.json
```

**Done when:** the offer shows under Service providers in the lab tenant and the subscription shows under My customers in the provider tenant.

#### Step 4. Verify the delegation

In the customer tenant, confirm the assignment and its state. Then, from the provider tenant, compare what you can actually see with the customer list using `scripts/check-delegations.py`. It exits 1 on any missing, disabled or unlisted delegation.

```bash
az managedservices assignment list --include-definition true \
  --query "[].{offer:properties.registrationDefinition.properties.registrationDefinitionName,state:properties.provisioningState}"
az account list --all -o json > accounts.json
python3 scripts/check-delegations.py data/expected-customers.csv accounts.json <provider-tenant-id>
```

**Done when:** the assignment is listed as succeeded and the check exits 0 for the lab customer.

#### Step 5. Roll out per customer

Onboard real customers one at a time, each with its approved offer. Through GitHub Actions, run the `terraform-deploy` workflow with stack `P01_LIGHTHOUSE` and the customer name, for example `CONTOSO`: it plans with OIDC and remote state, checks the plan against the project 11 policy rules, and applies the saved plan only after a reviewer approves. Re-running is safe because names come from `guid()`, so the same offer is updated, not duplicated. See `docs/terraform-workflow.md` at the repository root.

**Done when:** each customer is in `expected-customers.csv`, the check passes and monitoring and security reporting are confirmed from the provider tenant.

#### Step 6. Operate the access

Run `scripts/check-delegations.py` weekly. An unlisted delegation matters as much as a missing one, because it is access nobody is tracking. Schedule access reviews for the provider groups, since group membership is what grants access. Write the offboarding step: remove the assignment and the customer from the list.

**Done when:** the weekly check is scheduled, an access review is booked for each provider group and the offboarding step is written down.

<!-- rollout:end -->

## Verify

In the customer tenant:

```bash
az managedservices assignment list --include-definition true \
  --query "[].{offer:properties.registrationDefinition.properties.registrationDefinitionName,state:properties.provisioningState}"
```

In the provider tenant, check every expected customer at once:

```bash
az account list --all -o json > accounts.json
python3 scripts/check-delegations.py data/expected-customers.csv accounts.json <provider-tenant-id>
```

With the sample files the check exits 1 and reports three findings: one customer missing, one subscription disabled and one delegated subscription that is not on the customer list. Two of four expected customers pass. Run it weekly. An unlisted delegation is as important as a missing one, because it means access exists that nobody is tracking.

## Folder contents

| Path | What it is |
|---|---|
| `terraform/` | Terraform version of the Lighthouse offer, with optional just-in-time roles |
| `main.bicep` | Lighthouse registration definition and assignment, with optional eligible roles |
| `main.parameters.example.json` | Read-only offer |
| `main.parameters.elevated.example.json` | Read-only plus just-in-time Contributor with approval |
| `scripts/check-delegations.py` | Finds missing, disabled and unlisted delegations |
| `data/` | Sample customer list and sample `az account list` output |

## Design decisions

| Decision | Reason |
|---|---|
| Group-based authorizations | Joiners and leavers are handled in the provider tenant, with no change in the customer tenant. |
| Read-only first | Customers approve the smallest access that lets you monitor. Elevated access is a separate, reviewed request. |
| Change access is eligible, not standing | Nobody holds Contributor by default. Activation needs MFA, a time limit and an approver, and every activation is logged. |
| Approvers are a different group from engineers | One person cannot both request and approve their own change access. |
| Subscription scope | Lighthouse delegates subscriptions or resource groups, so the template targets the subscription to keep the standard consistent. |
| Deterministic names with `guid()` | Re-running the template updates the same offer and does not create duplicates. |
| A drift check from the provider side | The customer can remove the offer at any time, so the provider needs a regular check rather than an assumption. |

## Checklist

- [ ] Customer approves the offer and its roles in writing
- [ ] Provider groups exist, each with a named owner
- [ ] Engineers and approvers are separate groups
- [ ] Template deployed and assignment verified in the customer tenant
- [ ] Customer added to `expected-customers.csv` and the check passes
- [ ] Monitoring and security reporting confirmed from the provider tenant
- [ ] Access review scheduled for the provider groups
- [ ] Offboarding step written: remove the assignment and the customer from the list

## Going further

- Wrap the deployment in a pipeline that reads the customer list, deploys the right offer for each one and records the result.
- Publish the offer as a managed service offer in the marketplace if customers prefer to accept it there.
- Add GDAP for Microsoft 365 access so the same groups cover both Azure and Microsoft 365.
- Send the check output to a ticket queue or Teams channel so findings get an owner.
- Deploy the landing zone (project 04) straight after onboarding.
