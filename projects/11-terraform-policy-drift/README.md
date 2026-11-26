# 11. Terraform policy and drift control

Policy checks that read every Terraform plan on a pull request and block insecure changes before they merge, plus a nightly drift check that finds changes made outside Terraform and asks a person to decide what to do. Nothing is ever fixed automatically.

All names, IDs and data in this folder are placeholders or synthetic. Nothing here comes from a real customer. The Python policy checker and drift report were run against the sample plans in `samples/`, and the JSON and workflow YAML were parsed. Terraform and Open Policy Agent (conftest) were not available in the environment that built it, so the Rego policies were written and read through but not run, and the workflows have not run. The Rego policies do not read the exceptions file. Use the Python checker as the gate if you need exceptions.

## Overview

Infrastructure as code only protects you if every change goes through it and every change is checked. Two things break that in practice. A pull request quietly opens a storage account to the internet or an RDP port, and a tired reviewer misses it in a 400 line plan. Or someone fixes a problem in the portal at 2am, and the code and the cloud stop matching. This project closes both gaps: rules with IDs that read the plan and fail the pull request with a clear table, time-limited exceptions that need a security owner, and a nightly refresh-only plan that turns drift into a ranked issue for a human to adopt or revert.

### At a glance

| | |
|---|---|
| **Scenario** | Several engineers change Terraform for many customers, and you need proof that insecure changes cannot merge and portal changes are caught. |
| **Use it when** | You already deploy with Terraform through pull requests (project 10) and want guardrails before apply, not only alerts after. |
| **Look elsewhere when** | Resources are created outside Terraform (use Azure Policy deny and audit, project 04), or you need runtime posture across everything (use Defender for Cloud, project 36). |
| **You get** | Eight rules with IDs, a Python checker and matching Rego policies, an exceptions file with expiry dates, a drift report ranked by risk, GitHub Actions workflows, CODEOWNERS and a triage runbook. |
| **Main tools** | Terraform plan JSON, Python, Open Policy Agent (conftest), GitHub Actions, OIDC to Azure |
| **Effort** | Half a day to add to an existing Terraform pipeline. Each new rule is a few lines. |

## Where it is used

- Managed services providers where many engineers change code for many customers
- Banking and finance teams that must show change control evidence to auditors
- Healthcare and legal firms where a single public storage account is a reportable incident
- Any team that has had a portal change undone by the next Terraform apply

## My work on this

This folder is a generic rebuild. The real work covered:

- Policy checks on pull requests that block insecure Terraform changes
- Flagging drift between code and the cloud
- Requiring review before any drift fix is applied

Not in this folder: the real rule set and exception register, the repositories and pipelines it ran in, and any customer drift reports. The sample plans and drift file are synthetic.

## What it builds

| Rule | Blocks |
|---|---|
| AZ-STG-001 to 004 | Storage without HTTPS only, TLS below 1.2, public blob access, or public network access in production |
| AZ-NSG-001 | Inbound SSH or RDP from any or Internet, including port ranges such as `20-25` |
| AZ-KV-001 | Key Vault without purge protection |
| AZ-TAG-001 | Missing `owner`, `environment` or `cost-centre` tags |
| AZ-DEL-001 | Destroying or replacing storage, Key Vault, SQL databases or Recovery Services vaults |

Full rule text and the reason for each is in `policy/rules.md`.

- `scripts/check_plan.py` reads `terraform show -json` output, applies the rules and the exceptions file, prints text or a Markdown table, and exits 1 on any blocking finding
- `policy/rego/` holds the same rules for conftest, if your pipeline already uses Open Policy Agent
- `policy/exceptions.json` holds approved exceptions, each tied to one rule, one resource address and an expiry date
- `scripts/drift_report.py` reads a refresh-only plan, ranks each drifted resource HIGH, MEDIUM or LOW, and exits 2 when there is drift
- `pipelines/github-actions/` has the pull request gate and the nightly drift job, and `CODEOWNERS.example` puts policy changes behind the security owners

## Architecture

```mermaid
flowchart LR
    subgraph PR[Pull request]
      E[Engineer change] --> PL[terraform plan]
      PL --> J[tfplan.json]
      J --> CHK[check_plan.py<br/>and optional conftest]
      EXC[(exceptions.json<br/>with expiry)] --> CHK
      CHK -->|findings table| CMT[PR comment]
      CHK -->|exit 1| BLK[Merge blocked]
      CHK -->|exit 0| REV[Human review and merge]
    end
    subgraph Night[Every night]
      RO[terraform plan -refresh-only] --> DJ[drift.json]
      DJ --> DR[drift_report.py]
      DR -->|exit 2| ISS[Issue: adopt or revert]
    end
    ISS -->|fix through a new pull request| E
    OWN[CODEOWNERS<br/>security owners] -.->|must approve| EXC
```

## Drift decision flow

```mermaid
flowchart TD
    D[Drift found] --> R{Risk}
    R -->|HIGH| H[Same day. Check Activity Log for who and why]
    R -->|MEDIUM or LOW| M[Triage this week]
    H --> Q{Approved reason?}
    M --> Q
    Q -->|Yes| A[Adopt: change code in a pull request]
    Q -->|No| V[Revert: apply reviewed code]
    Q -->|No, and it weakens security| I[Treat as incident, revert first]
    A --> C[Next nightly run is clean]
    V --> C
    I --> C
```

## Use

Check a plan locally:

```bash
terraform plan -out tfplan && terraform show -json tfplan > tfplan.json
python3 scripts/check_plan.py tfplan.json --exceptions policy/exceptions.json
```

Try it with the samples (the `--today` flag pins the date so the output repeats):

```bash
python3 scripts/check_plan.py samples/plan-good.json --exceptions policy/exceptions.json --today 2026-11-27
python3 scripts/check_plan.py samples/plan-bad.json --exceptions policy/exceptions.json --today 2026-11-27
python3 scripts/drift_report.py samples/drift-refresh-only.json
```

Optional, with conftest installed:

```bash
conftest test tfplan.json -p policy/rego --all-namespaces
```

In a pipeline: copy this folder into the infrastructure repository as `policy-tools/`, copy the two workflows to `.github/workflows/`, and set the Azure client, tenant and subscription IDs as repository variables for OIDC login. Make the `terraform-policy` check required in the branch protection rule.

## Verify

Expected output with the samples:

- `plan-good.json`: `4 resource changes checked, 0 blocking, 0 under exception`, exit 0. The good plan includes an RDP rule from a Bastion subnet, which is allowed because the source is not the internet.
- `plan-bad.json`: 8 blocking findings (four storage rules on one account, two NSG findings including a `20-25` range that covers SSH, Key Vault purge protection, and a storage account destroy), plus one tag finding shown as an exception until 2026-12-31. Exit 1. The expired RDP exception is reported as no longer applying, so that rule blocks.
- `drift-refresh-only.json`: three HIGH items (Key Vault deleted, NSG rule added, storage public access turned on) and one LOW item (a tag), exit 2.

In the pipeline, a pull request with a finding shows the table as a comment and the required check fails.

## Folder contents

| Path | What it is |
|---|---|
| `policy/rules.md` | Rule IDs, what each blocks and why, exception process |
| `policy/exceptions.json` | Example exceptions, one valid and one expired |
| `policy/rego/` | The same rules for Open Policy Agent |
| `scripts/check_plan.py` | Plan checker, exit 1 on blocking findings |
| `scripts/drift_report.py` | Drift ranking, exit 2 on drift |
| `samples/` | Synthetic good plan, bad plan and refresh-only drift plan |
| `pipelines/github-actions/` | Pull request gate and nightly drift workflows |
| `pipelines/CODEOWNERS.example` | Security owners on policy and exceptions |
| `docs/drift-triage.md` | What to do with each drift finding |

## Design decisions

| Decision | Reason |
|---|---|
| Check the plan, not the code | The plan shows the real values after variables and modules resolve, so nothing hides in a default. |
| Rules have IDs | Findings, exceptions, reports and audit evidence all refer to the same thing. |
| Exceptions expire | A temporary exception cannot quietly become permanent. When it lapses the finding blocks again. |
| Exceptions need a security owner | The person who wants the exception cannot approve it. CODEOWNERS enforces that. |
| Destroying stateful resources blocks | A rename that forces replacement of a storage account is a data loss event, so it needs a named exception. |
| Drift detection reads only | An automatic revert can undo an emergency fix during an incident. A person decides. |
| Drift ranked by the attributes that changed | A tag change and a firewall change are not the same, and the queue should show that. |
| Python checker as the main gate, Rego as an option | Python runs anywhere with no extra install. Teams already on Open Policy Agent can use the Rego copy. |

## Checklist

- [ ] Policy check is a required status check on the main branch
- [ ] Direct pushes to main are blocked
- [ ] CODEOWNERS covers `policy/` and the exceptions file
- [ ] Every exception has a reason, an approver and an expiry date
- [ ] Nightly drift job runs for every customer state file
- [ ] Drift issues have an owner and a target date by risk
- [ ] Azure Policy deny rules back up the most important checks for changes made outside Terraform
- [ ] Rule changes are tested against the good and bad sample plans

## Going further

- Read the customer list from project 10 so the drift matrix updates itself.
- Send drift counts to Log Analytics and chart them per customer.
- Add rules for private endpoints on Key Vault and SQL, diagnostic settings, and allowed regions.
- Add unit tests for the Rego policies with `opa test`.
- Add a cost estimate step so large cost increases need an extra approval (project 13).
