# 12. CI/CD and SRE platform

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 12: CI/CD and SRE platform. Shared pipelines with scan gates, and alerts that page only when users hurt" width="100%"></p>

A shared delivery and reliability platform for application teams: pipeline templates with security scans and approvals, branch policies that make the pipeline mandatory, slot-swap deployments with automatic rollback, SLOs with error budgets, burn rate alerts that page only when users are hurt, and the on-call, runbook and RCA practice around them.

All names, IDs, addresses and data in this folder are placeholders or synthetic. Nothing here comes from a real customer. The SLO report was run against the synthetic request data, the shell script passed `bash -n`, and the YAML was parsed. The Bicep compiler, the Azure CLI and a Log Analytics workspace were not available in the environment that built it, so the Bicep was not compiled, the KQL was not run, and the pipelines have not run. The pipeline expects an application repository with a `Dockerfile`, `requirements.txt` and tests, which are not part of this folder. The Terraform version in `terraform/` passes `terraform fmt` and `terraform validate` in this repository's GitHub Actions workflow (see `docs/terraform-workflow.md` at the repository root), but has not been planned or applied.

## Overview

Teams that each build their own pipeline end up with ten different ways to ship, half of them without scans or approvals. Teams that alert on every CPU spike end up ignoring the pager. This project fixes both with one platform. Pipelines are built from shared templates, so every service gets tests, static analysis, dependency, secret and container scanning, and an approved path to production by default. Reliability is measured the way users feel it: an SLO per service, an error budget, and two burn rate alerts. A fast burn pages someone. A slow burn opens a ticket. Everything else waits for working hours. When something does break, the runbook says what to check first, and the RCA template turns it into actions.

### At a glance

| | |
|---|---|
| **Scenario** | Several teams ship services to Azure. Delivery is inconsistent, scans are optional, and on-call is noisy or missing. |
| **Use it when** | You want a paved road for application delivery with security gates, and alerting tied to user impact instead of server metrics. |
| **Look elsewhere when** | You deploy infrastructure, not applications (use projects 10 and 11), or you need full vulnerability management across the estate (project 35). |
| **You get** | Azure DevOps pipeline templates (build, scan, slot-swap deploy), a branch policy script, an SLO file and error budget report, KQL for SLIs and burn rates, Bicep for action groups and alerts, runbooks and an RCA template with a worked example. |
| **Main tools** | Azure DevOps Pipelines and Repos, Semgrep, Trivy, App Service slots, Application Insights, Azure Monitor log alerts, Bicep, KQL, Python |
| **Effort** | A day to wire one service. Each next service reuses the templates and needs only its SLO targets. |

## Where it is used

- Managed services providers and platform teams that support many application teams
- Banking and finance services where every production change needs an approval trail and scan evidence
- Customer-facing services in healthcare, hospitality and retail where uptime is a contract term
- Teams whose on-call rota is burning out on alerts that need no action

## My work on this

This folder is a generic rebuild. The real work covered:

- Pipeline templates with approvals and branch policies
- Azure Monitor alerting and on-call
- SLIs and SLOs
- RCAs and runbooks
- SAST, dependency and container scanning in the pipeline

Not in this folder: the application code and Dockerfile, the real service SLO targets, the paging tool integration, the dashboards, and any real incident or RCA. The RCA in `samples/` is synthetic and matches the synthetic request data.

## What it builds

- `pipelines/templates/build-and-scan.yml`: unit tests, Semgrep SAST, Trivy dependency and secret scan, container build, Trivy image scan, SARIF published, push only from main. Fails on findings at or above a chosen severity.
- `pipelines/templates/deploy-slot-swap.yml`: deploy to a staging slot, smoke test, swap, check production and swap back automatically if it is unhealthy.
- `pipelines/azure-pipelines.yml`: a service pipeline made only of those templates, with dev and an approved prod environment.
- `scripts/set-branch-policies.sh`: two reviewers (author excluded, reset on new push), required build, resolved comments, linked work item, squash merge only.
- `slo/slos.yaml` and `scripts/slo_report.py`: SLO targets, error budget and burn rate per alert window.
- `queries/`: availability and latency SLIs, error budget, fast and slow burn rate alerts.
- `bicep/monitoring.bicep`: page and ticket action groups, and the two burn rate alerts that load the KQL files directly.
- `runbooks/`, `templates/`, `samples/`, `docs/`: on-call guide, high error rate runbook, RCA template, synthetic RCA, scanning policy and ignore file example.

## Architecture

[![Hourly request counts and Service objectives feed Compute burn rates. Output and review paths show Budget remaining and Page threshold.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 12` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Hourly samples can hide short spikes. Preserve finer latency measurements.

### Reference design


```mermaid
flowchart LR
    subgraph Repo[Azure Repos]
      PR[Pull request] -->|branch policy| BP{2 reviewers<br/>build must pass<br/>comments resolved}
    end
    subgraph Pipe[Shared pipeline templates]
      T[Tests] --> S[SAST] --> D[Dependency and<br/>secret scan] --> B[Build image] --> C[Image scan] --> P[Push to ACR]
    end
    BP --> T
    P --> DEV[Dev: staging slot,<br/>smoke test, swap]
    DEV --> APR{Prod approval}
    APR --> PRD[Prod: staging slot,<br/>smoke test, swap,<br/>auto swap back]
    PRD --> AI[(Application Insights<br/>AppRequests)]
    AI --> F[Fast burn alert] --> PAGE[Page on-call]
    AI --> SL[Slow burn alert] --> TKT[Ticket]
    PAGE --> RB[Runbook] --> RCA[RCA and actions]
```

## From alert to fix

```mermaid
sequenceDiagram
    participant U as Users
    participant A as Azure Monitor
    participant O as On-call
    participant P as Pipeline
    U->>A: Errors rise, burn rate passes 14.4 in 1h and 5m
    A->>O: Page (severity 1)
    O->>O: Acknowledge, open runbook, check last deployment
    O->>P: Swap staging slot back (previous version)
    A-->>O: Short window clean, alert closes
    O->>O: RCA within 5 working days, actions with owners
    O->>P: Fix lands through the normal pipeline
```

## Use

Check the SLO maths on the synthetic data:

```bash
pip install pyyaml
python3 scripts/slo_report.py slo/slos.yaml data/requests-hourly.csv
```

Deploy alerting (pass the paging webhook at deploy time, never commit it):

```bash
az deployment group create -g rg-contoso-monitor -f bicep/monitoring.bicep \
  -p pagingWebhookUrl='<webhook-from-paging-tool>'
```

Apply branch policies and create the pipeline:

```bash
./scripts/set-branch-policies.sh https://dev.azure.com/contoso Platform checkout-api <build-definition-id>
```

1. Copy `pipelines/` into the application repository and create the pipeline from `azure-pipelines.yml`.
2. Create the environments `checkout-dev` and `checkout-prod`. Add an Approvals check (and optionally business hours) on `checkout-prod`.
3. Create a staging slot on each App Service.
4. Set the SLO targets for the service in `slo/slos.yaml` and in the `objective` line of the KQL files.

### Deploy with Terraform

Same action groups and burn rate alerts as the Bicep, reading the same KQL files. Pass the paging webhook as `TF_VAR_paging_webhook_url`, never in a file.

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars   # fill in real values, never commit this file
terraform init
terraform plan -out tfplan
terraform apply tfplan
```

Through GitHub Actions: run the `terraform-deploy` workflow with stack `P12_SLO_ALERTS`. It plans with OIDC and remote state, checks the plan against the project 11 policy rules, and applies the saved plan only after a reviewer approves. The repository CI runs `terraform fmt` and `terraform validate` on this stack on every change. See `docs/terraform-workflow.md` at the repository root.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 12: Assess delivery today, Set SLOs and policy, Wire one pilot service, Deploy burn rate alerts, Verify the gates, Roll out and operate" width="100%"></p>

#### Step 1. Assess delivery today

List each service, its owner, how it ships today and which scans and approvals it has. Check what pages the on-call rota now and how often, using the rules in `runbooks/on-call.md` as the target. Agree SLIs and SLO targets with each service owner, since the platform alerts on user impact, not on CPU.

**Done when:** every service in scope has an owner, agreed SLIs and agreed SLO targets.

#### Step 2. Set SLOs and policy

Set the service targets in `slo/slos.yaml` and in the `objective` line of the KQL files in `queries/`. Read `docs/scanning-policy.md` to agree what blocks and how exceptions work, using `samples/.trivyignore.example` as the pattern. Check the maths on the sample data first.

```bash
pip install pyyaml
python3 scripts/slo_report.py slo/slos.yaml data/requests-hourly.csv
```

**Done when:** the sample report shows availability attained 99.966% with the fast burn alert firing, and the real targets are written into the YAML and KQL.

#### Step 3. Wire one pilot service

Copy `pipelines/` into the application repository and create the pipeline from `azure-pipelines.yml`. Create the `checkout-dev` and `checkout-prod` environments and a staging slot on each App Service, then apply the branch policies.

```bash
./scripts/set-branch-policies.sh https://dev.azure.com/contoso Platform checkout-api <build-definition-id>
```

**Done when:** the pilot pipeline runs tests, Semgrep and Trivy scans, and deploys to dev through the staging slot swap.

#### Step 4. Deploy burn rate alerts

Deploy the action groups and the two burn rate alerts from `bicep/monitoring.bicep`, or the same resources from `terraform/`. Pass the paging webhook at deploy time and never commit it.

```bash
az deployment group create -g rg-contoso-monitor -f bicep/monitoring.bicep \
  -p pagingWebhookUrl='<webhook-from-paging-tool>'
```

**Done when:** `az monitor scheduled-query list -g rg-contoso-monitor` shows both alerts enabled, and a synthetic failure pages for fast burn and tickets for slow burn.

#### Step 5. Verify the gates

Open a pull request with a known vulnerable package and confirm the dependency scan fails the build and the pull request cannot be completed. Check that the policies are on main and that `checkout-prod` has an Approvals check with approvers who are not the authors.

```bash
az repos policy list --repository-id <repo-id> --branch main --query "[].type.displayName"
```

**Done when:** the vulnerable pull request is blocked and a prod deploy waits for approval.

#### Step 6. Roll out and operate

Move each next service onto the shared templates; it needs only its SLO targets. Link `runbooks/high-error-rate.md` from every alert description and run the rota with `runbooks/on-call.md`. Every incident over 30 minutes of customer impact gets an RCA within five working days using `templates/rca-template.md` (see `samples/rca-example.md`).

**Done when:** every service pipeline extends the templates, and a monthly review covers pages, false pages, scan findings and exceptions.

<!-- rollout:end -->

## Verify

The SLO report on the sample data prints 672 hours ending `2026-11-26T23:00:00Z` and:

```
availability: objective 99.9%, attained 99.966%, error budget left 66.5%
  fast-burn  last 1h burn rate   19.9 (threshold 14.4): FIRES -> page
  slow-burn  last 6h burn rate   11.6 (threshold 6): FIRES -> ticket

latency: objective 99.0%, attained 99.586%, error budget left 58.6%
  fast-burn  last 1h burn rate    3.0 (threshold 14.4): ok
  slow-burn  last 6h burn rate    1.7 (threshold 6): ok
```

It exits 1 because a page alert fires. The last three hours of the sample contain a synthetic incident, the one written up in `samples/rca-example.md`. The 28 day SLO is still met. That is the point of burn rates: they catch a fast problem long before the monthly number moves.

In Azure:

```bash
az monitor scheduled-query list -g rg-contoso-monitor --query "[].{name:name,enabled:enabled,severity:severity}"
az repos policy list --repository-id <repo-id> --branch main --query "[].type.displayName"
```

Then open a pull request with a known vulnerable package and confirm the dependency scan fails the build, and that the pull request cannot be completed.

## Folder contents

| Path | What it is |
|---|---|
| `terraform/` | Terraform for the action groups and burn rate alerts |
| `pipelines/azure-pipelines.yml` | Service pipeline built from templates |
| `pipelines/templates/` | Build and scan, slot-swap deploy |
| `scripts/set-branch-policies.sh` | Branch policies for main |
| `scripts/slo_report.py` | Error budget and burn rate report |
| `slo/slos.yaml` | SLIs, objectives and alert windows |
| `data/requests-hourly.csv` | 28 days of synthetic hourly request counts |
| `queries/` | SLI, error budget and burn rate KQL |
| `bicep/monitoring.bicep` | Action groups and burn rate alerts |
| `runbooks/` | On-call and high error rate |
| `templates/rca-template.md` | RCA template |
| `samples/` | Synthetic RCA and an ignore file example |
| `docs/scanning-policy.md` | What blocks, exceptions and reporting |

## Design decisions

| Decision | Reason |
|---|---|
| Pipelines are built from shared templates | A fix to a scan or a deploy step reaches every service at once, and no team can quietly skip a gate. |
| Branch policy makes the pipeline mandatory | A required build with two reviewers is what turns the templates into a control, not a suggestion. |
| Scans fail on HIGH and CRITICAL with a fix | Blocking on findings nobody can fix only teaches teams to ignore the gate. |
| Slot swap with automatic swap back | Rollback is one swap and takes seconds, and the previous version stays warm in staging. |
| Alert on SLO burn rate, not on CPU or single errors | Pages mean users are affected and the budget is going fast. Everything else is a ticket or a dashboard. |
| Two windows per alert | The long window proves it is real, the short window ends the alert as soon as it is fixed. |
| Paging webhook passed as a secure parameter | No secret in source control or deployment history. |
| RCAs are blameless and end in owned actions | The goal is a system that cannot fail the same way, not a name. |

## Checklist

- [ ] Every service pipeline extends the shared templates
- [ ] Branch policies applied to main in every repository
- [ ] Prod environment has an approvals check with approvers who are not the authors
- [ ] Each service has an owner, SLIs and agreed SLO targets
- [ ] Fast burn pages, slow burn tickets, both tested with a synthetic failure
- [ ] On-call rota, escalation and handover written down
- [ ] Runbook linked from every alert description
- [ ] RCA within five working days for incidents over 30 minutes, actions tracked to done
- [ ] Monthly review of pages, false pages, scan findings and exceptions

## Going further

- Use `extends` templates so a pipeline cannot remove a required stage.
- Add infrastructure checks from projects 10 and 11 to the same pull request.
- Add a release freeze when the error budget is spent, enforced as an environment check.
- Add synthetic availability tests from several regions as a second SLI source.
- Add a service dashboard per SLO with budget left and burn rate.
- Add DAST against the staging slot before the swap.

Related lab [B04 Transaction fraud triage](../../labs#b04)
