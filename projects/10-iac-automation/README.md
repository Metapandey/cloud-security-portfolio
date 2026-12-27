# 10. Infrastructure as code automation

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 10: Infrastructure as code automation. Onboard each customer on the same reviewed baseline with one CSV row" width="100%"></p>

Reusable Terraform, Bicep and ARM templates with a pipeline that validates every change, plans it for every customer environment and applies the reviewed plan after approval. A small script turns a customer list into variable files, so onboarding a new customer is one line in a CSV file and a pull request.

All names, IDs, address ranges and data in this folder are placeholders or synthetic. Nothing here comes from a real customer. The Terraform stack and modules pass `terraform fmt` and `terraform validate` in this repository's GitHub Actions workflow but have not been planned or deployed. The Bicep compiles in this repository's GitHub Actions, but it has not been deployed. The ARM template was parsed as JSON but not deployed. The customer script was run on the sample list and on a deliberately broken list, the JSON files were parsed and the pipeline YAML was parsed. The pipeline itself has not run. Run `terraform validate` and `az bicep build` first and expect small fixes.

## Overview

Hand-built environments drift apart. Each customer ends up slightly different, nobody can say what changed, and building a new one takes days. Infrastructure as code fixes that only if the code is reusable and the path to production is controlled. This project shows the parts that make it work at scale: modules with secure defaults that callers cannot switch off, one stack used for every customer, variable files generated from a single list, and a pipeline that plans every customer on every change and applies exactly what was reviewed.

### At a glance

| | |
|---|---|
| **Scenario** | You deploy the same Azure baseline for many customers or business units, and manual builds are slow and inconsistent. |
| **Use it when** | You onboard customers often, need every environment to look the same, or need an audit trail of who changed what. |
| **Look elsewhere when** | You need policy gates on pull requests and drift alerts (add project 11 on top), or you build one environment once (a single Bicep file is enough). |
| **You get** | Two Terraform modules and a customer stack, a Bicep Key Vault module with lint rules, an ARM Data Factory template, an Azure DevOps pipeline with templates, and a customer onboarding script. |
| **Main tools** | Terraform, Bicep, ARM, Azure DevOps Pipelines, workload identity federation, Python |
| **Effort** | A day to wire the pipeline in a lab. After that a new customer is a CSV row and a pull request. |

## Where it is used

- Managed services providers that onboard new customers onto the same baseline every month
- Banking, finance and healthcare teams that must show every change was reviewed before it reached production
- Platform teams that give product teams a self-service, pre-approved starting point
- Data teams that need Data Factory promoted from dev to prod the same way every time

## My work on this

This folder is a generic rebuild. The real work covered:

- Reusable Terraform, Bicep and ARM templates deployed through pipelines
- ARM based Azure Data Factory deployment
- Reusing the same code for multi-tenant customer onboarding
- Deployment time fell by 60%

Not in this folder: the real module library, customer variable files, the state storage set up, the Azure DevOps service connections and environments, and any pipeline run history. The Data Factory template is a small worked example, not a customer pipeline.

## What it builds

- `terraform/modules/spoke-network`: a spoke VNet, subnets from a map, one NSG per subnet and optional hub peering
- `terraform/modules/secure-storage`: a storage account with TLS 1.2, no shared keys, no public blobs, versioning, soft delete, firewall default deny and diagnostics
- `terraform/stacks/customer-baseline`: one stack that every customer uses, with name, tag and input validation
- `terraform/customers/*.tfvars`: one generated file per customer environment, plus the shared backend config
- `bicep/modules/keyvault.bicep`: a Key Vault with RBAC, purge protection and audit logs, called from `bicep/main.bicep`, with analyser rules raised to errors in `bicepconfig.json`
- `arm/data-factory/`: Data Factory with a managed identity, managed virtual network, Key Vault and lake linked services, datasets and a copy pipeline, with dev and prod parameter files
- `pipelines/`: validate, plan every customer in parallel, then apply saved plans after approval
- `scripts/new_customer.py`: validates the customer list and writes the variable files and pipeline matrix

## Architecture

[![Customer CSV and Subnet rules feed Validate allocation. Output and review paths show Customer matrix plan and Duplicate allocation.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 10` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Check mode writes no configuration and makes no cloud changes.

### Reference design


```mermaid
flowchart LR
    CSV[data/customers.csv] --> GEN[new_customer.py]
    GEN --> TFV[customers/*.tfvars]
    GEN --> MX[pipelines/customers.json]
    subgraph Code[Repository]
      MOD[Modules<br/>spoke-network, secure-storage]
      STACK[customer-baseline stack]
      BIC[Bicep Key Vault module]
      ARM[ARM Data Factory]
      MOD --> STACK
    end
    subgraph ADO[Azure DevOps pipeline]
      V[Validate] --> P[Plan per customer] --> A{Approval} --> AP[Apply saved plan]
    end
    TFV --> P
    MX --> P
    STACK --> P
    AP -->|OIDC, no secrets| SUBS[Customer subscriptions]
    P --> STATE[(Remote state<br/>one key per customer)]
    AP --> STATE
```

## How a change reaches production

```mermaid
sequenceDiagram
    participant E as Engineer
    participant R as Pull request
    participant P as Pipeline
    participant A as Approver
    participant Z as Azure
    E->>R: Change a module or add a customer row
    R->>P: Validate (fmt, validate, bicep lint, list checks)
    P->>R: Plan for every customer, plans attached as artifacts
    R->>R: Reviewer reads the plans, merges
    P->>P: Main branch: plan again and save
    P->>A: Waiting for approval on iac-customers
    A->>P: Approve
    P->>Z: Apply the exact saved plan per customer
```

## Use

Generate the customer files and check the list:

```bash
python3 scripts/new_customer.py data/customers.csv terraform/customers pipelines/customers.json
```

With the sample list it prints the four subnets carved for each of the four customer environments, for example `contoso-prod: snet-app 10.50.0.0/24, snet-data 10.50.1.0/24, snet-pe 10.50.2.0/25, snet-mgmt 10.50.2.128/26`, then `4 customer environments written`. Add `--check` to validate without writing.

A broken list stops the run. For a row with an upper case code, an unknown environment, a /23 that overlaps another customer and a duplicate row, it exits 1 and names each problem by line number.

Plan one customer locally:

```bash
cd terraform/stacks/customer-baseline
terraform init -backend-config=../../customers/backend.hcl -backend-config="key=contoso-prod.tfstate"
terraform plan -var-file=../../customers/contoso-prod.tfvars -out tfplan
```

Deploy the Bicep and ARM examples:

```bash
az deployment group create -g rg-contoso-prod-workload -f bicep/main.bicep -p customerCode=contoso environment=prod
az deployment group create -g rg-contoso-prod-data -f arm/data-factory/azuredeploy.json -p @arm/data-factory/parameters.prod.json
```

Pipeline set up in Azure DevOps:

1. Create a service connection with workload identity federation named `sc-iac-federated` and give it rights on the customer subscriptions (or delegate them with project 01).
2. Create the environment `iac-customers` and add an Approvals check with the change approvers group.
3. Create the pipeline from `pipelines/azure-pipelines.yml` and add it as build validation on the main branch.

### Deploy with Terraform

The Azure DevOps pipeline in this folder and the GitHub Actions workflow at the repository root do the same job. Use whichever platform you run.

```bash
cd terraform/stacks/customer-baseline
terraform init -backend-config=../../customers/backend.hcl -backend-config="key=contoso-prod.tfstate"
terraform plan -var-file=../../customers/contoso-prod.tfvars -out tfplan
terraform apply tfplan
```

Through GitHub Actions: run the `terraform-deploy` workflow with stack `P10_CUSTOMER_BASELINE` and the customer name. It plans with OIDC and remote state, checks the plan against the project 11 policy rules, and applies the saved plan only after a reviewer approves. The repository CI runs `terraform fmt` and `terraform validate` on this stack on every change. See `docs/terraform-workflow.md` at the repository root.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 10: Map the baseline, Build the customer list, Plan one customer, Validate all templates, Wire the gated pipeline, Onboard and audit" width="100%"></p>

#### Step 1. Map the baseline

Compare the current hand-built environments and agree one baseline: the spoke network, secure storage and Key Vault that every customer gets. Read `docs/module-standards.md` for the module, naming, tagging and tool choice rules, and keep security settings fixed inside `terraform/modules/` so callers cannot switch them off.

**Done when:** the baseline and module standards are agreed with the platform owner.

#### Step 2. Build the customer list

Put each real customer environment in `data/customers.csv` with its code, environment, subscription and address space. The script checks for bad codes, unknown environments, overlaps and duplicates, then writes the variable files and pipeline matrix. Add `--check` to validate without writing.

```bash
python3 scripts/new_customer.py data/customers.csv terraform/customers pipelines/customers.json
```

**Done when:** the script writes every environment and exits 0.

#### Step 3. Plan one customer

Point `terraform/customers/backend.hcl` at state storage with versioning, soft delete and no shared key access. Plan one lab customer locally from `terraform/stacks/customer-baseline`, with one state file per customer environment.

```bash
cd terraform/stacks/customer-baseline
terraform init -backend-config=../../customers/backend.hcl -backend-config="key=contoso-prod.tfstate"
terraform plan -var-file=../../customers/contoso-prod.tfvars -out tfplan
```

**Done when:** the plan shows only the expected baseline resources.

#### Step 4. Validate all templates

Run the Verify checks from `README.md` across Terraform, Bicep and the ARM Data Factory template before wiring the pipeline. `bicep/bicepconfig.json` raises analyser rules to errors.

```bash
terraform fmt -check -recursive terraform
(cd terraform/stacks/customer-baseline && terraform init -backend=false && terraform validate)
az bicep build --file bicep/main.bicep
az deployment group what-if -g rg-contoso-prod-data -f arm/data-factory/azuredeploy.json -p @arm/data-factory/parameters.prod.json
```

**Done when:** all four checks pass with no errors.

#### Step 5. Wire the gated pipeline

In Azure DevOps, create the `sc-iac-federated` service connection with workload identity federation and only the rights it needs. Create the `iac-customers` environment with an Approvals check whose approvers are not the authors. Create the pipeline from `pipelines/azure-pipelines.yml`, set it as build validation on main and block direct pushes. The `terraform-deploy` GitHub Actions workflow with stack `P10_CUSTOMER_BASELINE` and the customer name does the same job.

**Done when:** a pull request gets a plan for every customer and apply waits for approval.

#### Step 6. Onboard and audit

Onboard a new customer by adding a CSV row, regenerating the files and opening a pull request. Reviewers read the plans, and the pipeline applies the exact saved plan after approval. Keep the `plan-<customer>-<env>` artifacts with `tfplan.json` as the audit trail and as input to the policy checks in project 11. Turn off public network access in production variable files once private endpoints exist.

**Done when:** a new customer reaches production through one reviewed pull request with its plan artifact kept.

<!-- rollout:end -->

## Verify

```bash
terraform fmt -check -recursive terraform
(cd terraform/stacks/customer-baseline && terraform init -backend=false && terraform validate)
az bicep build --file bicep/main.bicep
az deployment group what-if -g rg-contoso-prod-data -f arm/data-factory/azuredeploy.json -p @arm/data-factory/parameters.prod.json
```

After a pipeline run, each customer has a `plan-<customer>-<env>` artifact with `tfplan.json`. That file is the input for the policy checks in project 11.

## Folder contents

| Path | What it is |
|---|---|
| `terraform/modules/` | Spoke network and secure storage modules |
| `terraform/stacks/customer-baseline/` | The one stack every customer uses |
| `terraform/customers/` | Generated variable files and backend config |
| `bicep/` | Key Vault module, example caller, analyser rules |
| `arm/data-factory/` | Data Factory template with dev and prod parameters |
| `pipelines/` | Main pipeline, templates to install Terraform, validate, plan and apply, generated matrix |
| `scripts/new_customer.py` | Customer list checker and file generator |
| `data/customers.csv` | Synthetic customer list |
| `docs/module-standards.md` | Module, naming, tagging and tool choice rules |

## Design decisions

| Decision | Reason |
|---|---|
| Security settings are fixed inside modules | A caller cannot turn off TLS, soft delete or purge protection by passing a variable. |
| One stack, many variable files | Every customer runs the same code, so a fix reaches all of them and differences are visible in one file. |
| Variable files generated from one list | Address overlaps and naming mistakes are caught before Terraform runs, and onboarding is a one line change. |
| One state file per customer environment | A failed apply or a lock affects one customer, not all of them. |
| Plan every customer on every change | A module change that breaks one customer shows up in review, not in production. |
| Apply the saved plan, not a new one | What gets applied is exactly what the approver read. A stale plan fails instead of doing something new. |
| Workload identity federation | No client secret exists to leak or rotate. |
| Public network access is off for production storage and on elsewhere | A lab plan works end to end. The stack turns it off when `environment` is `prod`, which rule AZ-STG-004 in project 11 also checks. This folder has no private endpoint, so add one before anything uses the production account. |
| ARM kept for Data Factory | Data Factory publishing produces ARM, so the template follows the service. New resources are written in Bicep. |

## Checklist

- [ ] State storage has versioning, soft delete and no shared key access
- [ ] Service connection uses federation and has only the rights it needs
- [ ] Approvals check on the apply environment, with approvers who are not the authors
- [ ] Pipeline set as build validation on main, direct pushes blocked
- [ ] `terraform fmt`, `validate` and Bicep lint pass in the pipeline
- [ ] Every customer environment has a plan artifact on every run
- [ ] Provider and Terraform versions pinned
- [ ] Every production storage account has a private endpoint, because the stack turns off its public access

## Going further

- Add policy checks on the plan JSON and nightly drift detection (project 11).
- Add security scanning and SLO alerting to the pipeline (project 12).
- Move modules to their own repository with tagged releases.
- Add a private endpoint module and switch the production defaults to private only.
- Publish Data Factory from its Git integration and deploy the generated ARM with the same approval flow.
