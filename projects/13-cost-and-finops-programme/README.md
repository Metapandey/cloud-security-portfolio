# 13. Cost and FinOps programme

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 13: Cost and FinOps programme. Make every Azure cost owned, then turn savings into changes on the bill" width="100%"></p>

A repeatable way to keep cloud spend under control across many customers: a tagging standard that makes every cost attributable, budgets and forecast alerts, a right-sizing and clean-up engine, a rule for when to buy reservations, and a monthly review that turns findings into savings that show up on the bill.

All names, IDs, addresses and data in this folder are placeholders or synthetic. Nothing here comes from a real customer, and the prices are illustrative, not a price sheet. The three Python reports were run on the synthetic data, the JSON and YAML files were parsed and the scripts compiled with `py_compile`. The Bicep compiler, Terraform, PowerShell, the Azure CLI and Resource Graph were not available in the environment that built it, so the Bicep and PowerShell were not compiled or run, the Terraform was not formatted or validated locally, and the Resource Graph queries were not run. The repository CI runs `terraform fmt` and `terraform validate` on the stack. Nothing has been planned or applied against a subscription.

## Overview

Cloud bills grow quietly. A VM is sized for a launch day that never came, a test environment stays on over the weekend, a disk outlives the server it served, a Windows licence is paid twice, and nobody can say which customer or team a charge belongs to. Fixing it once helps for a quarter. Fixing it as a routine keeps it fixed.

This project is that routine. Tags say who pays and who to ask. Budgets and forecast alerts warn before month end instead of after. A right-sizing report ranks the changes by money saved, in a fixed order so savings are never counted twice: resize first, then licensing, then schedules for non-production, then reservations for what is left and steady. A clean-up list finds resources nobody uses. A monthly review with the service owners decides what to do, and a saving only counts once the next bill shows it.

### At a glance

| | |
|---|---|
| **Scenario** | You run Azure for several customers or business units. Bills rise each month, nobody can say who owns the growth, and savings ideas never turn into changes. |
| **Use it when** | You want one programme that works the same way for every customer: tagging, budgets, right-sizing, commitments and a monthly report. |
| **Look elsewhere when** | You need an automatic scanner that reacts to events (planned project 56), you only need a one-off clean-up of one subscription (Azure Advisor and the Resource Graph queries here are enough), or the spend is in AWS or Google Cloud (the method carries over, the scripts and policies do not). |
| **You get** | A tagging standard with a compliance checker and policy, budget alerts in Bicep and Terraform, a right-sizing and clean-up report, a showback, forecast and anomaly report, Resource Graph queries, a backfill script, runbooks and a customer report template, all with synthetic data. |
| **Main tools** | Azure Cost Management and Budgets, Azure Policy, Azure Resource Graph (KQL), Azure Monitor metrics, Bicep, Terraform, PowerShell, Python |
| **Effort** | A day to run the first inventory and reports for one customer. An hour to deploy budgets and the tag policy. The first savings usually reach the bill in the following month. |

## Where it is used

- Managed services providers that carry the cloud bill for many customers and need to show each one where the money goes
- Banking and finance customers where every charge must trace to a cost centre and every change has an approver
- Healthcare, legal and hospitality customers with a steady production core and busy, forgotten test environments
- Organisations moving workloads in waves who need to stop paying for old and new environments at the same time

## My work on this

This folder is a generic rebuild. The real work covered:

- Right-sizing of virtual machines and other resources
- Tagging, so cost could be attributed per customer
- Budgets and alerts
- Reservations
- Cost reporting across customers
- Together these cut cloud and licensing spend by about 40%

Not in this folder: real cost data, customer price agreements, the reservations that were bought, the real tag values, the dashboards, and any customer report. The percentages in the sample output below belong to the synthetic data, which is deliberately wasteful, and are not results.

## What it builds

- `scripts/tag_compliance.py`: checks an inventory against the tagging standard, reports problems by kind and the cost of the resources that fail. Exits 1 below the minimum compliance, so it can gate a pipeline.
- `scripts/rightsizing.py`: ranked savings from resizing, Azure Hybrid Benefit, non-production schedules, reservations and clean-up of orphaned resources. It changes nothing.
- `scripts/cost_report.py`: month against month, budget forecast per customer (ok, warn, over), largest increases, cost with no cost centre and day-level anomalies. Exits 1 when a forecast is over budget or an anomaly is found.
- `scripts/generate_sample_data.py`: rebuilds the synthetic CSV files from a fixed seed.
- `scripts/Set-TagsFromResourceGroup.ps1`: copies missing tags from the resource group, never overwrites, supports `-WhatIf`.
- `config/`: tagging standard, illustrative VM prices, savings rules and thresholds, customer budgets.
- `bicep/budgets.bicep` and `terraform/`: a monthly subscription budget with actual and forecast alerts, optional budgets per resource group, and one tag policy assigned once per required tag.
- `queries/`: Resource Graph queries for orphaned disks, idle public IPs, stopped but not deallocated VMs, old snapshots, empty App Service plans, missing tags and reservation candidates.
- `runbooks/`, `templates/`, `docs/`: monthly review, reservation decision, anomaly response, customer report template and the tagging standard.

## Architecture

[![Resource inventory and Required tags feed Attribute spend. Output and review paths show Coverage ratio and Missing owner.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 13` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Reconcile the export with billing totals before allocating actual spend.

### Reference design


```mermaid
flowchart LR
    subgraph Estate[Customer subscriptions]
      R[Resources with<br/>required tags]
    end
    TP[Tag policy<br/>audit, then deny] --> R
    R --> CM[(Cost Management<br/>daily export)]
    R --> RG[(Resource Graph<br/>and Monitor metrics)]
    CM --> CR[cost_report.py<br/>showback, forecast, anomalies]
    RG --> TC[tag_compliance.py]
    RG --> RS[rightsizing.py<br/>resize, licence, schedule,<br/>reserve, clean up]
    BUD[Budgets<br/>actual and forecast alerts] --> MB[Shared mailbox]
    CR --> REV{Monthly review<br/>with service owners}
    TC --> REV
    RS --> REV
    REV --> ACT[Agreed actions<br/>with owners]
    ACT --> BILL[Next bill<br/>verifies the saving]
    BILL --> CM
```

## From spike to fix

```mermaid
sequenceDiagram
    participant C as Cost export
    participant F as FinOps lead
    participant O as Service owner
    participant P as Policy and budget
    C->>F: Report flags a test scale set at 4 times its normal daily cost
    F->>F: Check it is not a one-off charge, read owner and application tags
    F->>O: Is this expected? Resource, cost per day, start date
    O-->>F: No, a load test was never stopped
    F->>O: Deallocate it now, delete after agreement
    F->>P: Add a size limit for non-production and a budget on the group
    F->>C: Confirm the next days are back to normal and record the cost
```

## Use

Run the reports on the synthetic data. Python 3 and `pyyaml` are the only requirements.

```bash
pip install pyyaml
python3 scripts/tag_compliance.py data/resources.sample.csv config/tagging-standard.json
python3 scripts/rightsizing.py data/resources.sample.csv config/vm-sizes.json config/finops-rules.yaml --csv savings.csv
python3 scripts/cost_report.py data/cost-daily.sample.csv config/budgets.yaml
```

To use your own data, replace the CSV files with an export from Cost Management (`date, customer, environment, cost_centre, meter_category, cost`) and an inventory joined with CPU and memory peaks from Azure Monitor (same columns as `data/resources.sample.csv`), and replace the prices in `config/vm-sizes.json` with your own price sheet.

Deploy budgets and the tag policy to a lab subscription. The policy starts in `Audit`, so nothing existing or new is blocked.

```bash
az deployment sub create -l westeurope -f bicep/budgets.bicep \
  -p amount=5000 contactEmails='["finops@contoso.example"]'
az deployment sub create -l westeurope -f bicep/tag-policy.bicep
```

Backfill tags from the resource group, preview first:

```powershell
./scripts/Set-TagsFromResourceGroup.ps1 -SubscriptionId 00000000-0000-0000-0000-000000000000 -WhatIf
```

### Deploy with Terraform

The same budget and tag policy as the Bicep. `tag_policy_effect` defaults to `Audit`. Resource group budgets are off until you list existing groups in `resource_group_budgets`, so a lab deploy needs no other resources.

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars   # fill in real values, never commit this file
terraform init
terraform plan -out tfplan
terraform apply tfplan
```

Through GitHub Actions: run the `terraform-deploy` workflow with stack `P13_FINOPS`. It plans with OIDC and remote state, checks the plan against the project 11 policy rules, and applies the saved plan only after a reviewer approves. See `docs/terraform-workflow.md` at the repository root.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 13: Baseline cost and tags, Adapt config and prices, Deploy budgets in Audit, Backfill and right-size, Roll out and enforce, Run the monthly review" width="100%"></p>

#### Step 1. Baseline cost and tags

Export daily cost from Cost Management and an inventory joined with CPU and memory peaks from Azure Monitor, in the same columns as `data/cost-daily.sample.csv` and `data/resources.sample.csv`. Agree the required tags with each customer using `docs/tagging-standard.md`, then measure the gap.

```bash
pip install pyyaml
python3 scripts/tag_compliance.py data/resources.sample.csv config/tagging-standard.json
```

**Done when:** you know the compliance percentage and the monthly cost of untagged resources for each customer.

#### Step 2. Adapt config and prices

Replace the illustrative prices in `config/vm-sizes.json` with your own price sheet before any saving is quoted. Set thresholds in `config/finops-rules.yaml`, customer budgets and anomaly settings in `config/budgets.yaml`, and allowed values in `config/tagging-standard.json`. Fill `terraform/terraform.tfvars.example` as `terraform.tfvars` if you deploy with Terraform, and never commit it.

**Done when:** the reports run on real exports with your prices and budgets.

#### Step 3. Deploy budgets in Audit

Deploy budgets and the tag policy to a lab subscription. The policy starts in `Audit`, so nothing existing or new is blocked. Send alerts to a monitored shared mailbox.

```bash
az deployment sub create -l westeurope -f bicep/budgets.bicep \
  -p amount=5000 contactEmails='["finops@contoso.example"]'
az deployment sub create -l westeurope -f bicep/tag-policy.bicep
```

**Done when:** `az consumption budget list` shows the budget and a resource created without the `owner` tag is reported as non-compliant.

#### Step 4. Backfill and right-size

Preview the tag backfill, which copies missing tags from the resource group and never overwrites. Then rank savings and run the Resource Graph queries in `queries/` for orphaned disks, idle IPs, old snapshots and empty plans. Nothing is changed by these reports.

```powershell
./scripts/Set-TagsFromResourceGroup.ps1 -SubscriptionId 00000000-0000-0000-0000-000000000000 -WhatIf
```

```bash
python3 scripts/rightsizing.py data/resources.sample.csv config/vm-sizes.json config/finops-rules.yaml --csv savings.csv
```

**Done when:** `savings.csv` lists ranked changes, each with a service owner to approve it.

#### Step 5. Roll out and enforce

Deploy budget and forecast alerts to every subscription, through Bicep or the `terraform-deploy` workflow with stack `P13_FINOPS`, which applies only after a reviewer approves. Switch the tag policy `effect` to `Deny` once the backlog is cleared. Every resize, delete and reservation is approved by the service owner and logged, and reservations follow `runbooks/reservation-decision.md`.

**Done when:** every subscription has budget alerts and the tag policy is scheduled or set to Deny.

#### Step 6. Run the monthly review

Each month run the reports with `runbooks/monthly-finops-review.md`, fill `templates/customer-cost-report.md` for each customer, and handle spikes with `runbooks/anomaly-response.md`.

```bash
python3 scripts/cost_report.py data/cost-daily.sample.csv config/budgets.yaml
```

**Done when:** each customer gets a monthly report and every saving is tracked to "verified on bill".

<!-- rollout:end -->

## Verify

Tag compliance on the sample data exits 1, because 86.4% is under the 95% minimum:

```
44 resources checked against 5 required tags
compliant: 38 (86.4%), minimum 95%
monthly cost of non-compliant resources: 1,273.60 of 9,722.70 (13.1%)

problems by kind:
  missing owner            3
  invalid cost_centre      1
  invalid environment      1
  missing cost_centre      1
  missing application      1

non-compliant resources, most expensive first:
  sthealthdocs01       contoso-health          365.00  missing application
  vm-health-dev01      contoso-health          280.00  invalid cost_centre 'CC-12'
  vm-hosp-test02       contoso-hospitality     280.00  invalid environment 'production'
  vm-hosp-dev02        contoso-hospitality     183.00  missing owner; missing cost_centre
  vm-bank-dev02        contoso-bank             88.80  missing owner
  disk-health-old01    contoso-health           76.80  missing owner
```

The right-sizing report exits 0. The sample estate is made wasteful on purpose, so the total is large:

```
inventory: 44 resources, current monthly cost 9,722.70

action                 items  monthly saving   share
right-size                11        1,852.80   19.1%
hybrid benefit            10        1,820.00   18.7%
non-prod schedule         10          708.00    7.3%
reservation               13          876.26    9.0%
delete orphans            11          321.05    3.3%
total                               5,578.11   57.4%
a 3 year term on the same reservations would add 500.72 a month
```

The report then lists the ten largest changes, for example `vm-hosp-test01  560.00 -> 21.00  resize to Standard_D2s_v5; apply Hybrid Benefit; schedule to 30% uptime`.

The cost report exits 1 because one forecast is over budget and an anomaly was found. The last three days of the sample contain a synthetic incident, a test scale set left running:

```
cost data to 2026-11-26, 26 of 30 days of November elapsed, currency USD

budget forecast by customer
  customer                     Oct   Nov to date  forecast   budget   used  status
  contoso-bank              24,252        20,719    23,906   28,000    85%  ok
  contoso-health            16,233        14,095    16,264   17,000    96%  WARN
  contoso-hospitality       11,995        11,387    13,139   11,500   114%  OVER

largest increases, daily average Nov against Oct, as a 30 day amount
  Virtual Machines        +1,733
  Storage                   +235
  Software licences         +225

cost with no cost centre tag: 2,772 of 46,201 (6.0%) in Nov to date

anomalies in the last 7 days
  2026-11-24  contoso-hospitality nonprod Virtual Machines: 239 against a normal 59
  2026-11-25  contoso-hospitality nonprod Virtual Machines: 230 against a normal 58
  2026-11-26  contoso-hospitality nonprod Virtual Machines: 232 against a normal 58
```

The inventory and the cost export are separate samples and are not reconciled to each other.

In Azure:

```bash
az consumption budget list --query "[].{name:name,amount:amount,grain:timeGrain}"
az policy assignment list --query "[?starts_with(name,'finops-tag-')].{name:name,mode:enforcementMode}"
az graph query -q "$(cat queries/orphaned-disks.kql)" --query "data[].{name:name,sizeGb:sizeGb,ageDays:ageDays}"
```

Then create a resource without the `owner` tag and confirm the policy reports it as non-compliant.

## Folder contents

| Path | What it is |
|---|---|
| `scripts/tag_compliance.py` | Tag checker and cost of the gaps |
| `scripts/rightsizing.py` | Ranked savings report |
| `scripts/cost_report.py` | Showback, forecast and anomaly report |
| `scripts/generate_sample_data.py` | Rebuilds the synthetic CSV files |
| `scripts/Set-TagsFromResourceGroup.ps1` | Tag backfill from the resource group |
| `config/tagging-standard.json` | Required tags, allowed values, patterns, minimum compliance |
| `config/vm-sizes.json` | Illustrative prices and sizes |
| `config/finops-rules.yaml` | Thresholds for resize, schedule, licence, reservation and clean-up |
| `config/budgets.yaml` | Customer budgets and anomaly settings |
| `data/` | Synthetic inventory (44 resources) and daily cost (Sep to Nov 2026) |
| `bicep/budgets.bicep` | Subscription budget with actual and forecast alerts |
| `bicep/tag-policy.bicep` | Required tag policy, audit by default |
| `terraform/` | Terraform for the same budget and policy |
| `queries/` | Resource Graph queries for clean-up, tags and reservation candidates |
| `runbooks/` | Monthly review, reservation decision, anomaly response |
| `templates/customer-cost-report.md` | Report to hand to each customer |
| `docs/tagging-standard.md` | The standard and how tags get applied |

## Design decisions

| Decision | Reason |
|---|---|
| Five required tags, one of them a team mailbox | Fewer tags get filled in properly. A mailbox outlives a person, so the owner stays reachable. |
| Policy starts in Audit, then Deny | A deny rule on day one breaks deployments and gets switched off. Audit builds the backlog, the backfill script clears it, and Deny keeps it clear. |
| Savings are applied in a fixed order | Resize before licence before schedule before reservation. A reservation bought on a VM you later shrink is wasted, and the same VM must not count its saving twice. |
| Reservations only for steady production compute | Dev and test machines are scheduled off. Reserving them pays for hours they do not run. |
| 1 year term by default | The saving is smaller than a 3 year term, but the commitment is easier to live with while architecture still changes. The report shows what 3 years would add. |
| Forecast alerts as well as actual alerts | Actual alerts arrive when the money is already spent. A forecast alert arrives while there is time to act. |
| Anomaly baseline skips days already flagged | Otherwise a multi-day incident widens its own baseline and stops being reported by day three. |
| Clean-up is a list for a person, not an automatic delete | Disks and snapshots hold data. The owner confirms, a snapshot comes first, and production items check the retention policy. |
| A saving counts only when the bill shows it | Recommendations are cheap. The review record tracks each saving to "verified on bill". |
| Prices in a separate config file | Illustrative numbers must never be mistaken for real ones. Swap in your own price sheet in one place. |

## Checklist

- [ ] Required tags agreed with each customer and written into deployment templates
- [ ] Tag policy assigned in Audit mode, backlog owner and date set, switch to Deny scheduled
- [ ] Budget and forecast alerts on every subscription, sent to a monitored shared mailbox
- [ ] Daily cost export running to a storage account
- [ ] Inventory with CPU and memory peaks refreshed monthly
- [ ] `config/vm-sizes.json` replaced with your own prices before any saving is quoted
- [ ] Every resize, delete and reservation approved by the service owner and logged
- [ ] Reservation utilisation reviewed monthly, renewal decision 60 days before the end
- [ ] Customer cost report sent each month with savings tracked to "verified on bill"
- [ ] Anomaly response practised once with a synthetic spike

## Going further

- Add a timer-triggered function that runs the Resource Graph clean-up queries and opens tickets (planned project 56).
- Add a Modify policy with a managed identity that inherits tags from the resource group.
- Add allowed VM sizes and allowed regions policies to non-production subscriptions.
- Add Azure Advisor and the retail prices API as inputs, so the report uses real prices.
- Add unit cost metrics, for example cost per user or per transaction, so growth in spend can be read against growth in use.
- Feed the cost export into Power BI or a dashboard artifact with budget status per customer.

Related lab [F02 AI token budgets](../../labs#f02)

Related lab [F01 Azure cost allocation](../../labs#f01)

Related lab [F05 Cost recommendation assistant](../../labs#f05)
