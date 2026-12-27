# Terraform workflow

Public portfolio CI validates examples without a cloud login. Cloud jobs can run only from the main branch of a private repository with the variable `ENABLE_CLOUD_JOBS` set to `true`. Do not enable them for a sample run. Terraform state and plans can contain sensitive values even when outputs omit them. Protect both separately.

Every project that deploys infrastructure has a Terraform root module, and one set of GitHub Actions workflows covers all of them. Projects that also have Bicep keep it, so you can use whichever tool your team runs.

## The stacks

| Stack ID | Project | Folder | Cloud |
|---|---|---|---|
| P01_LIGHTHOUSE | 01 Multi-tenant onboarding | `projects/01-multi-tenant-onboarding-lighthouse/terraform` | Azure |
| P02_AKS | 02 AKS platform | `projects/02-aks-platform/terraform` | Azure |
| P03_LAKEHOUSE | 03 Lakehouse | `projects/03-lakehouse-data-platform/terraform` | Azure |
| P04_LANDING_ZONE | 04 Landing zones | `projects/04-secure-azure-landing-zones/terraform` | Azure |
| P05_SITE_RECOVERY | 05 Migration and DR | `projects/05-migration-dr-programme/terraform` | Azure |
| P06_AWS_DR_SITE | 06 Cross-cloud DR | `projects/06-cross-cloud-dr-aws/terraform` | AWS |
| P07_AWS_TRANSIT | 07 Hybrid networking | `projects/07-multicloud-hybrid-networking/aws` | AWS |
| P07_AZURE_EXPRESSROUTE | 07 Hybrid networking | `projects/07-multicloud-hybrid-networking/azure/terraform` | Azure |
| P07_GCP_INTERCONNECT | 07 Hybrid networking | `projects/07-multicloud-hybrid-networking/gcp` | Google Cloud |
| P08_BACKUP | 08 Backup and DR | `projects/08-backup-and-dr/terraform` | Azure |
| P09_AVD | 09 Azure Virtual Desktop | `projects/09-avd-100-users/terraform` | Azure |
| P10_CUSTOMER_BASELINE | 10 IaC automation | `projects/10-iac-automation/terraform/stacks/customer-baseline` | Azure |
| P12_SLO_ALERTS | 12 CI/CD and SRE | `projects/12-cicd-sre-platform/terraform` | Azure |
| P13_FINOPS | 13 Cost and FinOps | `projects/13-cost-and-finops-programme/terraform` | Azure |
| P16_GCP_SECURITY | 16 Google Cloud security | `projects/16-google-cloud-security/terraform` | Google Cloud |
| P17_ZT_IDENTITY | 17 Zero Trust identity architecture | `projects/17-zero-trust-identity/terraform` | Microsoft Entra ID |

Project 11 has no stack of its own. Its policy checker and drift report are the gates inside the workflows.

The list lives in `.github/terraform-stacks.json`. The repo checks fail if a folder with `.tf` files is missing from it, so a new project cannot skip the workflow.

## How it flows

```mermaid
flowchart LR
    subgraph CI[terraform-ci: every push and pull request]
      D[Pick changed stacks] --> F[fmt] --> I[init, no backend] --> V[validate]
      V --> L[TFLint and Trivy<br/>reported]
      R[Repo checks: registry, JSON, YAML,<br/>Python, shell, policy samples, writing rules]
    end
    subgraph DEP[terraform-deploy: run by hand]
      P[OIDC login] --> ST[Remote state in Azure Storage] --> PL[plan] --> PG{Policy gate<br/>project 11}
      PG -->|blocked| X[Stop]
      PG -->|clean| ART[Saved plan artifact]
      ART --> APR{Reviewer approves<br/>production environment}
      APR --> AP[Apply the saved plan]
    end
    subgraph DR[terraform-drift: weekly]
      RO[Refresh-only plan] --> RP[Drift report] --> IS[Issue for a person]
    end
    CI --> DEP
    AP --> DR
```

| Workflow | When | What blocks | Needs cloud access |
|---|---|---|---|
| `terraform-ci` | Every pull request and push to main, only for stacks whose project changed (all stacks when `.github/` changes) | `fmt`, `init`, `validate`, repo checks | No |
| `terraform-deploy` | Run by hand: pick a stack, plan or apply, optional destroy | Plan errors, policy findings, missing approval | Yes |
| `terraform-drift` | Mondays, or by hand | Nothing. It reports. | Yes |

Each selected stack gets a TFLint report and a Trivy configuration report. Trivy runs with a read-only source mount, built-in checks and no network. Tool failures block the job. Policy findings are advisory and appear in the job summary and SARIF artifact. TFLint is advisory.

## One-time set up for deployments

You only need this for `terraform-deploy` and `terraform-drift`. The CI workflow works with no set up.

1. **State storage.** Create a storage account with a `tfstate` container, versioning and soft delete on, and shared key access off.
2. **Azure identity.** Create an app registration or user-assigned managed identity with a federated credential for this repository (subject `repo:<owner>/<repo>:environment:plan` and another for `environment:production`). Give it `Storage Blob Data Contributor` on the state container and the rights each stack needs on its target scope. Stack 17 manages Microsoft Entra ID, so its identity also needs Microsoft Graph application permissions (`Policy.ReadWrite.ConditionalAccess`, `Policy.Read.All`, `Group.ReadWrite.All`, `Application.ReadWrite.All`, `Directory.Read.All`) with admin consent, instead of an Azure role on a subscription.
3. **AWS and Google Cloud (only for stacks 06, 07 and 16).** An IAM role trusted for GitHub OIDC, and a Google workload identity provider and service account.
4. **Repository variables:** `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `TFSTATE_RESOURCE_GROUP`, `TFSTATE_STORAGE_ACCOUNT`, and when used `AWS_ROLE_ARN`, `AWS_REGION`, `GCP_WIF_PROVIDER`, `GCP_SERVICE_ACCOUNT`.
5. **Secrets per stack:** `TFVARS_<STACK_ID>`, for example `TFVARS_P09_AVD`, holding the real `terraform.tfvars` content. Real IDs never go in the repository. Secret inputs such as the paging webhook for P12 go in as `TF_VAR_` style lines in the same secret. P01 and P10 are deployed once per customer, so they need one secret for each: `TFVARS_P01_LIGHTHOUSE_CONTOSO`.
6. **Environments:** `plan` with no reviewers, and `production` with required reviewers who are not the people running the plan.

## Checks for the rest of the code

The `code-checks` workflow runs on every pull request and on `main`. It needs no cloud credentials and deploys nothing:

- **Bicep:** compiles every file. An error fails the check, a linter warning is listed.
- **PowerShell:** parses every script and runs PSScriptAnalyzer. Errors fail the check, warnings are listed.
- **Samples:** runs the sample checks of every project that has them, and fails on a crash or a failed self-check.

The scripts are in `.github/scripts`. They show that the code is well formed, not that it works in a tenant.

## Running a deployment

1. Actions, `terraform-deploy`, Run workflow.
2. Pick the stack and `plan`. Read the plan and the policy table in the run summary.
3. Run again with `apply`. The apply job waits for a reviewer on the `production` environment, then applies exactly the plan from that run.
4. After the first successful apply, set `"drift": true` for the stack in `.github/terraform-stacks.json` so the weekly drift check covers it. For P01 and P10, also add the customer to `customers`.

## Run the same checks locally

```bash
cd projects/<project>/terraform
terraform fmt -check -recursive
terraform init -backend=false
terraform validate
tflint --init --config ../../../.tflint.hcl && tflint --config ../../../.tflint.hcl
terraform plan -out tfplan && terraform show -json tfplan > tfplan.json
python3 ../../11-terraform-policy-drift/scripts/check_plan.py tfplan.json
```

Paths to `.tflint.hcl` and the policy checker depend on how deep the stack folder is.

## Design decisions

| Decision | Reason |
|---|---|
| One registry, one set of workflows | Every stack gets the same gates, and adding a project is one line. |
| CI validates without credentials | Pull requests from anyone can be checked safely, and validation never touches a cloud account. |
| Only changed stacks are validated | Fast feedback and fewer runner minutes. A change to the workflows themselves checks everything. |
| State in Azure Storage for every cloud | One place to protect, back up and audit. Each stack has its own state key. |
| Real variable values in secrets, not files | Subscription, tenant and account IDs never land in the repository. |
| Apply only the saved plan, after approval | What the reviewer read is exactly what runs. A stale plan fails instead of doing something new. |
| Policy gate before the plan is saved | An insecure plan never reaches the approval step. |
| Drift is reported, not fixed | An automatic revert could undo an emergency change. A person decides. |
| Concurrency per stack | Two runs cannot change the same state at the same time. |
| One state file per customer for P01 and P10 | With a shared state, onboarding a second customer would replace the first. The workflow refuses to run these stacks without a customer name. |
