# 03. Lakehouse data platform

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 03: Lakehouse data platform. One private, governed data lake that feeds trusted data to Power BI" width="100%"></p>

A private data lake on Azure with bronze, silver and gold zones, Databricks for processing, Data Factory for ingestion and a SQL serving layer for Power BI.

All names, IDs and data here are placeholders or synthetic. Nothing comes from a real customer. The Terraform passes `terraform fmt` and `terraform validate` in this repository's GitHub Actions workflow (see `docs/terraform-workflow.md` at the repository root), but it has not been planned or applied against a real subscription. The PySpark notebook and SQL were not run against a live workspace. Treat all of it as a starting point and test it in a lab subscription first.

## Overview

Business data usually sits in many places: on-premises databases, files and SaaS tools. Reports built straight from those sources are slow, inconsistent and hard to secure. A lakehouse brings the data into one governed store, cleans it in stages and serves a trusted version to analysts. This project builds that platform with private networking and role-based access from the start.

### At a glance

| | |
|---|---|
| **Scenario** | Reports pull straight from many source systems, so numbers do not match and nobody knows who can see what. |
| **Use it when** | You need one governed store for analytics, with private networking, group-based access and a clean layer for Power BI. |
| **Look elsewhere when** | Data volumes are small and one SQL database is enough, or the organisation has already standardised on Microsoft Fabric. |
| **You get** | Terraform for a private lake, Key Vault, Data Factory and Databricks, a medallion notebook, an ACL script and a serving view. |
| **Main tools** | ADLS Gen2, Databricks, Data Factory, Synapse serverless SQL, Key Vault, private endpoints, Terraform |
| **Effort** | A day for the platform in a lab, then one source at a time. |

## Where it is used

- Finance and banking teams that need consistent reporting from several source systems
- Healthcare organisations that need analytics while keeping sensitive data controlled
- Any company that wants to move from spreadsheets and one-off extracts to governed data in Power BI
- Teams that need to know who can see which data, and to classify it

## My work on this

This folder is a generic rebuild. The platforms it comes from were built for finance and healthcare customers and the pattern was reused across 5+ customers:

- Built ADLS Gen2 lakes with bronze, silver and gold zones, processed with Databricks
- Built Azure Data Factory pipelines that pull from on-premises SQL, files and SaaS sources
- Locked the platform down with private endpoints, RBAC and ACLs, and Key Vault
- Classified data with Microsoft Purview
- Served the gold layer through Synapse and SQL to Power BI
- Deployed all of it as code so each new customer starts from the same pattern

Not in this folder: the Data Factory pipelines, the Synapse workspace and the Purview setup. They are listed under Going further.

## What it builds

- ADLS Gen2 storage with `bronze`, `silver` and `gold` containers, no public network access and no shared keys
- Private endpoints and private DNS for the lake (blob and dfs) and for Key Vault
- A Key Vault with RBAC authorization and purge protection
- Azure Data Factory with a managed virtual network and a managed identity
- A Databricks workspace and an access connector for Unity Catalog
- Role assignments by Entra group: engineers on the account, analysts on the gold container only
- A medallion notebook on synthetic data, an ACL script for folder level access and a serving view for Synapse serverless SQL

## Architecture

[![Bronze sales rows and Silver quality rules feed Clean and deduplicate. Output and review paths show Gold regional totals and Quarantine bad rows.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 03` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · The local SQL calculation omits Delta transaction and Spark partition behavior.

### Reference design


```mermaid
flowchart LR
    S1[(On-premises SQL)] --> ADF
    S2[(Files)] --> ADF
    S3[(SaaS sources)] --> ADF
    ADF[Data Factory<br/>managed VNet] --> B[(Bronze<br/>raw Delta)]
    B --> DBX[Databricks<br/>PySpark]
    DBX --> S[(Silver<br/>clean Delta)]
    S --> DBX
    DBX --> G[(Gold<br/>business Delta)]
    G --> SQL[Synapse serverless SQL<br/>serving views]
    SQL --> PBI[Power BI]
    KV[Key Vault] -.secrets.-> ADF
    PV[Purview] -.scans and classifies.-> B
    PV -.-> S
    PV -.-> G
```

Everything inside the platform is reached over private endpoints.

## Zones

| Zone | Contents | Who writes | Who reads |
|---|---|---|---|
| Bronze | Data as received, plus ingestion time and source file | Data Factory, Databricks | Engineers |
| Silver | Typed, de-duplicated, quality checked. Rejected rows go to a quarantine table | Databricks | Engineers |
| Gold | Business aggregates and conformed tables | Databricks | Engineers and analysts |

## Deploy

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars   # fill in real values
terraform init
terraform validate
terraform plan -out tfplan
terraform apply tfplan
```

Prerequisites: a virtual network with a subnet for private endpoints, two Entra groups (engineers and analysts), and a way to reach the lake from where Terraform runs, for example a pipeline agent inside the network.

## After deploy

1. **Unity Catalog:** create a storage credential in Databricks from `databricks_access_connector_id`, then external locations for `bronze`, `silver` and `gold`.
2. **Notebook:** import `databricks/medallion_pipeline.py`, set the `storage_account` widget and run it. It creates a few synthetic rows, including a duplicate, a bad quantity and a bad date, so you can see the quality rules work.
3. **Folder access:** where groups need different folders in gold, run `scripts/set-acls.sh <account> <folder> <group-id>`.
4. **Serving layer:** run `sql/serving_views.sql` on a Synapse serverless database after replacing the account name, then connect Power BI to the `serving` schema.
5. **Purview:** register the storage account as a source in Microsoft Purview and schedule a scan so data is classified. This step is done in Purview and is not in the Terraform.

### Run it through the shared Terraform workflow

This project is Terraform first, so the steps above already use it.

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars   # fill in real values, never commit this file
terraform init
terraform plan -out tfplan
terraform apply tfplan
```

Through GitHub Actions: run the `terraform-deploy` workflow with stack `P03_LAKEHOUSE`. It plans with OIDC and remote state, checks the plan against the project 11 policy rules, and applies the saved plan only after a reviewer approves. The repository CI runs `terraform fmt` and `terraform validate` on this stack on every change. See `docs/terraform-workflow.md` at the repository root.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 03: Map sources and owners, Deploy the lab platform, Run the pilot notebook, Verify private access, Serve gold to Power BI, Promote to production" width="100%"></p>

#### Step 1. Map sources and owners

List the source systems (on-premises SQL, files, SaaS tools) and a data owner for each. Agree the quality rules for silver and the retention and backup settings for each zone with those owners. Create two Entra groups, engineers and analysts, each with an owner, and a subnet for private endpoints.

**Done when:** every source has an owner, quality rules are written down and both Entra groups exist.

#### Step 2. Deploy the lab platform

Fill in `terraform/terraform.tfvars` from the example and deploy to a lab subscription first. Run it from somewhere that can reach the lake over the private network, for example a pipeline agent inside the network. Shared keys are off, so every call uses Entra ID.

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars   # fill in real values
terraform init
terraform validate
terraform plan -out tfplan
terraform apply tfplan
```

**Done when:** the apply completes and the lake and Key Vault are reachable only through their private endpoints.

#### Step 3. Run the pilot notebook

In Databricks, create a storage credential from the `databricks_access_connector_id` output, then external locations for `bronze`, `silver` and `gold`. Import `databricks/medallion_pipeline.py`, set the `storage_account` widget and run it. The synthetic rows include a duplicate, a negative quantity, a quantity that is not a number and a bad date, so you can see the quality rules work before real data arrives.

**Done when:** the quarantine table holds three rows and `daily_sales` shows EMEA on 2026-01-05 with 2 orders and APAC on 2026-01-06 with 1 order.

#### Step 4. Verify private access

Prove the network and access model. Use `scripts/set-acls.sh <account> <folder> <group-id>` where groups need different folders in gold.

```bash
curl -I https://<storage-account>.dfs.core.windows.net/        # should fail from outside the network
nslookup <storage-account>.dfs.core.windows.net               # private IP inside the network
az storage fs file list -f gold   --account-name <account> --auth-mode login   # as an analyst: works
az storage fs file list -f silver --account-name <account> --auth-mode login   # as an analyst: denied
```

**Done when:** the public call fails, the name resolves to a private IP and an analyst can read gold but not silver.

#### Step 5. Serve gold to Power BI

Replace the account name in `sql/serving_views.sql`, run it on a Synapse serverless database and connect Power BI to the `serving` schema, so reports never touch the lake directly. Register the storage account as a source in Microsoft Purview and schedule a scan. Purview is set up in the portal, not in this Terraform.

**Done when:** a Power BI report reads from the `serving` schema and the first Purview scan has run with its classifications reviewed.

#### Step 6. Promote to production

Run the `terraform-deploy` workflow with stack `P03_LAKEHOUSE` through GitHub Actions. It plans with OIDC and remote state, checks the plan against the project 11 policy rules and applies the saved plan only after a reviewer approves. Then bring sources in one at a time, each with its own Data Factory pipeline (not included in this folder) and agreed quality rules.

**Done when:** production runs from an approved plan, the checklist in the README is complete and the first real source reaches gold.

<!-- rollout:end -->

## Verify

```bash
# No public path to the lake: this should fail from outside the network
curl -I https://<storage-account>.dfs.core.windows.net/

# Inside the network the name should resolve to a private IP
nslookup <storage-account>.dfs.core.windows.net

# Analysts can read gold and cannot read silver
az storage fs file list -f gold   --account-name <account> --auth-mode login   # as an analyst: works
az storage fs file list -f silver --account-name <account> --auth-mode login   # as an analyst: denied
```

After running the notebook on the synthetic rows, the quarantine table should hold three rows (the negative quantity, the quantity that is not a number and the invalid date). Run the notebook twice: the counts stay the same. The duplicate order is dropped in silver, so `daily_sales` should show two rows: EMEA on 2026-01-05 with 2 orders, and APAC on 2026-01-06 with 1 order.

## Design decisions

| Decision | Reason |
|---|---|
| Three zones in separate containers | Access and retention can differ by zone, and RBAC can be scoped to one container. |
| Shared keys off, Entra ID only | No account keys to leak or rotate. Every call is tied to an identity. |
| Private endpoints for dfs and blob | Data never travels over the public internet. |
| RBAC on the container, ACLs for folders | RBAC is simple and auditable. ACLs only where folder level control is really needed. |
| Access connector for Databricks | The workspace reaches the lake through a managed identity, with no stored secret. |
| Quarantine table in silver | Bad rows are kept for review and do not silently disappear. |
| Delta format | Gives ACID writes, schema enforcement and time travel on the lake. |
| Serving through SQL views | Power BI never touches the lake and analysts get a stable contract. |

## Checklist

- [ ] Private endpoint subnet and DNS resolution tested
- [ ] Entra groups exist and have owners
- [ ] Unity Catalog credential and external locations created
- [ ] Quality rules agreed with the data owner and added to silver
- [ ] ACLs set for any folder level restrictions
- [ ] Purview scan scheduled and classifications reviewed
- [ ] Retention and backup settings agreed for each zone

## Going further

- Add Data Factory pipelines and linked services for each source. They are not included here.
- Move Databricks to VNet injection with secure cluster connectivity and a private front end.
- Provision the Synapse workspace and a dedicated SQL pool in Terraform if you need more than serverless.
- Add a Purview account in Terraform and automate source registration.
- Add data quality tests (for example expectations on silver) to the pipeline and alert on failures.
- Add a deployment pipeline that promotes notebooks and infrastructure from dev to test to prod.
