# 01. Multi-tenant onboarding with Azure Lighthouse

A repeatable way for a managed services provider to get delegated, least-privilege access to many customer tenants without sharing credentials or creating guest accounts.

All IDs in this folder are placeholders. Nothing here comes from a real customer.

## Overview

A managed services provider runs many customer tenants. Logging in to each one with separate accounts, or sharing admin credentials, does not scale and is hard to audit. Azure Lighthouse lets the provider manage customer subscriptions from its own tenant, with access that the customer approves, limits to specific roles and can remove at any time. This project turns that into one standard, repeatable onboarding step.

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

## What it does

- Defines one standard offer in code (`main.bicep`) that delegates a customer subscription to the provider tenant.
- Maps provider Entra groups to built-in roles, so access follows group membership and not individual users.
- Starts with read-only roles (Monitoring Reader, Security Reader, Reader). Add higher roles per customer, with an approval and an expiry plan.

## Architecture

1. In the provider tenant, create the Entra groups that will receive access and note their object IDs.
2. Copy `main.parameters.example.json` to `main.parameters.json` and fill in the provider tenant ID and group IDs.
3. In the customer tenant, an owner of the subscription deploys the template.
4. The customer sees the offer under Service providers, and the provider sees the subscription under My customers.
5. Providers then manage the subscription from their own tenant, with Log Analytics, Azure Policy and Defender for Cloud reporting across all onboarded customers.

## Deploy

Run as an Owner of the customer subscription:

```bash
az login --tenant <customer-tenant-id>
az account set --subscription <customer-subscription-id>
az deployment sub create \
  --location westeurope \
  --template-file main.bicep \
  --parameters @main.parameters.json
```

## Verify

```bash
az managedservices assignment list --include-definition true
```

From the provider tenant, the customer subscription should now appear in the subscription list and in the Azure portal under My customers.

## Design decisions

| Decision | Reason |
|---|---|
| Group-based authorizations | Joiners and leavers are handled in the provider tenant, with no change in the customer tenant. |
| Read-only first | Customers approve the smallest access that lets you monitor. Elevated access is a separate, reviewed request. |
| Subscription scope | Lighthouse delegates subscriptions or resource groups, so the template targets the subscription to keep the standard consistent. |
| Deterministic names with `guid()` | Re-running the template updates the same offer and does not create duplicates. |

## Onboarding checklist

- [ ] Customer approves the offer and its roles in writing
- [ ] Provider groups exist and have an owner
- [ ] Template deployed and assignment verified
- [ ] Monitoring and security reporting confirmed from the provider tenant
- [ ] Access review scheduled for the provider groups

## Going further

Wrap the deployment in a pipeline that reads a customer list, deploys the template for each one and records the result. That is the step that turns one onboarding into a repeatable process.
