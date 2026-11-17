# 01. Multi-tenant onboarding with Azure Lighthouse

A repeatable way for a managed services provider to get delegated, least-privilege access to many customer tenants without sharing credentials or creating guest accounts.

All IDs in this folder are placeholders. Nothing here comes from a real customer.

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
