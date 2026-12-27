# 04. Secure Azure landing zones

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 04: Secure Azure landing zones. Guardrails, logging and network boundaries in place before workloads land" width="100%"></p>

A standard Azure landing zone that you can deploy again and again: management groups, a hub and spoke network, central logging, a policy baseline mapped to common compliance frameworks, Key Vault, Defender for Cloud and Azure Arc onboarding.

All IDs and names in this folder are placeholders. Nothing here comes from a real customer. The Bicep was not compiled and nothing was deployed, because the Bicep CLI and the Azure CLI are not installed in the environment that built it. The JSON files and shell scripts were checked with `python json` and `bash -n`. Run `az bicep build` on each file first and expect small API-version or syntax fixes. `cidrSubnet()` needs a recent Bicep version. The Terraform version in `terraform/` passes `terraform fmt` and `terraform validate` in this repository's GitHub Actions workflow (see `docs/terraform-workflow.md` at the repository root), but has not been planned or applied.

## Overview

A subscription with nothing around it is where most cloud security problems start: no structure for policy, no central logs, open networks, secrets in odd places and no way to show an auditor what is in place. A landing zone fixes this once, up front. It gives every workload a place to live that already has guardrails, logging and network boundaries, so teams do not each solve security on their own.

### At a glance

| | |
|---|---|
| **Scenario** | New subscriptions appear with no guardrails, no central logs and open networks, and an audit is coming. |
| **Use it when** | You onboard a new customer or business unit to Azure, or need to show ISO 27001, HIPAA, GDPR or SOC 2 controls from day one. |
| **Look elsewhere when** | You are building a single sandbox (use the Sandbox management group only), or a large enterprise needs the full Azure Landing Zone accelerator. |
| **You get** | Bicep for management groups, a policy initiative, hub and spoke, logging, Defender for Cloud and Key Vault, plus Arc onboarding and check queries. |
| **Main tools** | Management groups, Azure Policy, Log Analytics, Defender for Cloud, Key Vault, Azure Arc, Bicep |
| **Effort** | Half a day to deploy, longer to agree the policy exemptions with the customer. |

## Where it is used

- Managed services providers that onboard many customers onto one standard
- Regulated customers (banking, finance, healthcare, legal) that must show ISO 27001, HIPAA, GDPR or SOC 2 controls
- Companies that grow by adding subscriptions and need policy to apply to all of them by inheritance
- Hybrid estates where on-premises or other-cloud servers must be governed from Azure through Azure Arc

## My work on this

This folder is a generic rebuild. The real landing zones covered:

- Management groups, hub and spoke networking and central logging
- Azure Policy initiatives mapped to ISO 27001, HIPAA, GDPR and SOC 2
- Key Vault, Defender for Cloud and Azure Arc
- The result was reused as the onboarding standard for 50+ customers

Not in this folder: customer-specific policy exemptions, identity and Conditional Access design, ExpressRoute or VPN connectivity, and the reporting around onboarding. See projects 01, 17 and 40.

## What it builds

- A management group tree: Platform (Identity, Management, Connectivity), Landing Zones (Corp, Online), Sandbox and Decommissioned
- A custom policy initiative with six checks (allowed regions, required tag, secure transfer for storage, restricted storage network access, no public IPs on network interfaces, NSG on every subnet) and an assignment that starts in report-only mode
- Optional assignments of built-in regulatory initiatives for compliance reporting
- A platform resource group with a hub VNet, a spoke VNet, peering in both directions, an NSG on every subnet and an optional Azure Firewall with a default route from the spoke
- A Log Analytics workspace, the subscription activity log exported to it, and Defender for Cloud plans turned on
- A Key Vault with RBAC, purge protection, no public access, a private endpoint, private DNS and audit logs sent to the workspace
- A script to onboard servers outside Azure through Azure Arc
- Resource Graph and Log Analytics queries for checking the result
- A control theme map and an onboarding runbook in `docs/`

## Architecture

[![Bicep parameters and Tag and retention rules feed Check baseline. Output and review paths show Plan count and Coverage gaps.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 04` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Confirm inherited policies and firewall routing in the target subscription.

### Reference design


```mermaid
flowchart TB
    subgraph MG[Management groups]
      R[Contoso] --> P[Platform]
      R --> LZ[Landing Zones]
      R --> SB[Sandbox]
      R --> DC[Decommissioned]
      P --> ID[Identity]
      P --> MA[Management]
      P --> CO[Connectivity]
      LZ --> CORP[Corp]
      LZ --> ON[Online]
    end
    POL[Policy baseline and<br/>regulatory initiatives] -.inherited.-> R
    subgraph SUB[Platform subscription]
      HUB[Hub VNet<br/>firewall subnet, gateway subnet] <-->|peering| SP[Spoke VNet<br/>app, data, private endpoint]
      SP --> PE[Private endpoint] --> KV[Key Vault]
      LAW[Log Analytics]
      DEF[Defender for Cloud]
    end
    KV -->|audit logs| LAW
    SUB -->|activity log| LAW
    ARC[Servers outside Azure<br/>Azure Arc] --> DEF
```

## Deploy

Copy `bicep/main.parameters.example.json` to `bicep/main.parameters.json` and `bicep/policy.parameters.example.json` to `bicep/policy.parameters.json`. Fill in the placeholders. Replace the all-zero initiative ID in `regulatoryInitiativeIds` with real built-in initiative IDs, or set the array to `[]`.

```bash
export PLATFORM_SUB=<platform-subscription-id>
export PREFIX=contoso
./scripts/deploy.sh
```

The script deploys the management groups, moves the platform subscription under `<prefix>-management`, deploys the policy baseline in report-only mode, then deploys the platform subscription. To onboard a server outside Azure, run `scripts/arc-onboard.sh` on it with the service principal values in the environment.

Key Vault purge protection is on, so a deleted vault name stays reserved for 90 days. Pick names with that in mind in a lab.

### Deploy with Terraform

Covers the same scope as the three Bicep files in one stack: management groups and the policy baseline (set `deploy_management_groups = false` if you lack tenant level rights), hub and spoke with optional firewall, central logging, Key Vault with a private endpoint, Defender plans and the activity log export.

With `deploy_firewall = true` all outbound spoke traffic goes through the firewall, which allows only Microsoft Entra ID, Azure Monitor, Azure Resource Manager, Windows Update and the host names in `allowed_egress_fqdns` (`allowedEgressFqdns` in Bicep). Everything else is blocked and logged to Log Analytics. Add what your workloads need before you switch it on, and expect to add a few more after reading the log.

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars   # fill in real values, never commit this file
terraform init
terraform plan -out tfplan
terraform apply tfplan
```

Through GitHub Actions: run the `terraform-deploy` workflow with stack `P04_LANDING_ZONE`. It plans with OIDC and remote state, checks the plan against the project 11 policy rules, and applies the saved plan only after a reviewer approves. The repository CI runs `terraform fmt` and `terraform validate` on this stack on every change. See `docs/terraform-workflow.md` at the repository root.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 04: Agree the design inputs, Fill in the parameters, Deploy in report-only, Verify the baseline, Enforce in production, Operate and prove it" width="100%"></p>

#### Step 1. Agree the design inputs

Work through `docs/onboarding-standard.md` with the customer: prefix, region and allowed regions, address spaces (checked for overlap with on-premises and other spokes), firewall on or off, log retention and the frameworks in scope. Use `docs/compliance-mapping.md` to show which control themes the baseline covers and record any gaps in a risk register.

**Done when:** every input in the onboarding standard has an agreed value and the frameworks in scope are listed.

#### Step 2. Fill in the parameters

Copy `bicep/main.parameters.example.json` to `bicep/main.parameters.json` and `bicep/policy.parameters.example.json` to `bicep/policy.parameters.json`. Replace the all-zero initiative ID in `regulatoryInitiativeIds` with real built-in initiative IDs, or set it to `[]`. The Bicep was not compiled, so run `az bicep build` on each file and confirm the allowed locations, required tag and secure transfer policy IDs with `az policy definition show --name <guid>`.

**Done when:** every Bicep file builds and the parameter files have no placeholders left.

#### Step 3. Deploy in report-only

Deploy to a lab tenant first. `scripts/deploy.sh` deploys the management groups, moves the platform subscription under `<prefix>-management`, deploys the policy baseline in report-only mode, then deploys the platform subscription. Step 1 needs tenant root management group access. Purge protection keeps a deleted vault name reserved for 90 days, so pick lab names with care.

```bash
export PLATFORM_SUB=<platform-subscription-id>
export PREFIX=contoso
./scripts/deploy.sh
```

**Done when:** all four deployment steps finish without errors.

#### Step 4. Verify the baseline

Run the read-only checks and save the output. Then run `queries/policy-compliance.arg.kql` and `queries/untagged-resources.arg.kql` in Resource Graph.

```bash
./scripts/verify.sh
```

**Done when:** the management group tree matches the design, `lz-baseline` and any `reg-*` assignments show `DoNotEnforce`, the four Defender plans are Standard and the vault reports purge protection on, public access disabled and RBAC on.

#### Step 5. Enforce in production

Deploy to production in report-only mode and wait for one full compliance scan (about 24 hours). Review non-compliant resources with `queries/policy-compliance.arg.kql`, fix them or record an exemption with an owner and an expiry date, then switch `enforcementMode` to `Default`. With Terraform, run the `terraform-deploy` workflow with stack `P04_LANDING_ZONE`, which applies only after a reviewer approves the plan.

**Done when:** every exemption has an owner and an expiry date and enforcement is switched on.

#### Step 6. Operate and prove it

Onboard servers outside Azure with `scripts/arc-onboard.sh`, run on each server with the service principal values in the environment. Use `queries/activity-log-changes.kql` to show recent changes to policy and Defender settings, and attach the `verify.sh` output to the onboarding record as evidence. Review exemptions monthly: an exemption with no expiry date is a gap.

**Done when:** the `verify.sh` output is on the onboarding record and a monthly exemption review is scheduled.

<!-- rollout:end -->

## Verify

```bash
./scripts/verify.sh
```

Expected: the management group tree shows the groups above, the policy assignments `lz-baseline` and any `reg-*` entries are listed as `DoNotEnforce`, the four Defender plans appear as Standard, and the vault reports purge protection on, public access disabled and RBAC on.

Then run the queries in `queries/`:

- `policy-compliance.arg.kql` lists non-compliant resources by assignment (Resource Graph)
- `untagged-resources.arg.kql` lists resource types missing the cost tag (Resource Graph)
- `activity-log-changes.kql` shows recent changes to policy and Defender settings (Log Analytics, after the activity log export has run)

## Design decisions

| Decision | Reason |
|---|---|
| Policy starts in `DoNotEnforce` | Teams see what would break before anything is blocked. Switch to `Default` after the first review. |
| Policy at the management group, not per subscription | New subscriptions inherit the baseline the moment they are moved in. |
| Built-in definitions inside one custom initiative | Microsoft maintains the rules. The initiative only groups them and sets parameters. |
| Regulatory initiatives are assigned separately and report only | They give the compliance view without blocking deployments, and they can be swapped per customer. |
| Key Vault with RBAC and no public access | One access model, no access policies to drift, and no data plane reachable from the internet. |
| Firewall off by default | It is the largest cost line in a lab. The route table and next hop are ready when you turn it on. |
| Defender plans looped with `@batchSize(1)` | The pricing API rejects parallel updates. |
| Everything as code | Each customer is a parameter file, so the result is reviewable and repeatable. |

## Checklist

- [ ] Prefix, region and address spaces agreed and checked for overlap
- [ ] Management groups deployed and platform subscription moved in
- [ ] Policy deployed in report-only mode and compliance scan reviewed
- [ ] Exemptions recorded with owner and expiry date
- [ ] Enforcement switched on
- [ ] Platform template deployed and `verify.sh` output saved
- [ ] Regulatory initiatives assigned for each framework in scope
- [ ] Servers outside Azure onboarded through Arc where needed

## Going further

Add the connectivity pieces (VPN or ExpressRoute gateway) in the hub, deployIfNotExists policies that attach diagnostic settings automatically, Microsoft Sentinel on the workspace, and a pipeline that deploys one parameter file per customer. The NSG, public IP and storage network policy IDs were checked against the Microsoft Learn policy reference. Confirm the others (allowed locations, required tag, secure transfer) with `az policy definition show --name <guid>` before deploying.

Related lab [B01 Banking landing zone](../../labs#b01)

Related lab [B03 Bank oversight register](../../labs#b03)
