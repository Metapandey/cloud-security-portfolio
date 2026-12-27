# 20. Identity lifecycle and governance

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 20: Identity lifecycle and governance. Joiner, mover and leaver flows with access packages, Lifecycle Workflows and access reviews, so access follows the HR record" width="100%"></p>

A kit for running the joiner, mover and leaver cycle for employees, contractors and guests on Microsoft Entra ID, so access follows the HR record: the right access on day one, the old team's access gone after a move, and nothing left after the leave date. It holds a lifecycle standard, a renderer and dry-run-first deploy script for entitlement management (access packages and their policies) and Lifecycle Workflows, an audit and an HR feed planner that run on sample data, six KQL queries, six runbooks and three templates.

All names, IDs and data in this folder are placeholders or synthetic. Nothing here comes from a real customer, and the group IDs in `config/params.example.json` are examples that the deploy script refuses to apply. Terraform, Bicep and PowerShell are not used. The two Python tools and the renderer were run on the sample data and their real output is in the Verify section, the JSON files were parsed, the Python files passed `py_compile` and the shell scripts passed `bash -n`. The deploy script was run in dry run mode only: its apply path, including the check that refuses example IDs and an existing catalog, was never run, and nothing was sent to a tenant. The KQL queries were not run. The policy body, the access review settings, the attribute rule target and the Lifecycle Workflows task IDs follow the Microsoft Learn reference. Four things were not checked there and need confirming in your tenant: the `requestorManager` subject set used for manager approvers and reviewers, the `catalog` field on the access package body, the shape of the time based trigger and the scope rule, and the exact argument names of the Temporary Access Pass task. Test in a lab tenant before anything reaches production users.

## Overview

Access almost always has a start and rarely has an end. A new hire gets the access of whoever they sat next to. A person who changes team keeps the old team's access and adds the new one. A leaver is disabled when someone remembers, and the group memberships, application roles and shared files stay. Contractors and guests are the worst case: no end date, no sponsor, and nobody who would notice they have gone quiet. Each of these is small on its own. Together they are the findings an auditor writes first.

This project turns the lifecycle into one written standard that the tools read. People are employees, contractors or guests, and each type has the attributes an account must have before it exists. Access comes in three layers: a baseline and a department package that are assigned by rule from the user record, and requested packages with an owner, an approval, an expiry and a review. Packages that must never be held together are listed, so separation of duties is checked rather than hoped for. An audit compares the real directory with the standard and ranks each gap. A planner reads the HR feed and says, row by row, which joiners can be created, which movers need something first, and which leavers are late. The renderer writes the Microsoft Graph bodies for the catalog, access packages, policies and Lifecycle Workflows from the same standard, so the design and the tenant cannot drift apart quietly.

### At a glance

| | |
|---|---|
| **Scenario** | People join, change team and leave all the time, access piles up on the way, and you have to show that new starters, movers, leavers, contractors and guests each get the right access for the right time. |
| **Use it when** | You set up or fix joiner, mover and leaver processes, move access to requested and approved packages with an end date, run access reviews on a schedule, or need evidence that leavers lose access on the leave date. |
| **Look elsewhere when** | You need to cut standing administrator roles (project 19), design the whole identity model and Conditional Access (projects 17 and 18), connect applications with SAML, OIDC and SCIM or set up guest access between tenants (project 21), control access held by applications and service principals (project 23), or write a findings report for a tenant you do not own (project 25). |
| **You get** | A lifecycle standard in `config/lifecycle-standard.json`, a renderer and dry-run-first deploy script for the catalog, ten access packages and five Lifecycle Workflows, two Python tools that run on sample data (twelve audit checks and an HR feed planner), six KQL queries, six runbooks, three templates and a note on gotchas. |
| **Main tools** | Microsoft Entra ID Governance (entitlement management with access packages, Lifecycle Workflows, access reviews), Microsoft Graph through `az rest`, KQL in Log Analytics and Sentinel, Python 3, Bash |
| **Effort** | A day to run the checks and deploy to a lab. Two to four weeks to agree packages, owners and the HR feed with the business. One review cycle (90 days for the sensitive packages) before you can call it steady state. |

## Where it is used

- Banking and finance teams that must show an auditor that access ends when employment ends, and that nobody can both raise and approve a payment
- Healthcare and legal firms where staff, locums and outside advisers touch sensitive records and every extra access needs an owner who said yes
- Hospitality and manufacturing groups with high turnover and many contractors, where the people who joined and left last month are the main risk
- Education organisations and managed service providers with large guest populations, where nobody knows who invited whom

## My work on this

This folder is a generic rebuild. The real work covered:

- I designed joiner, mover and leaver flows, so access follows the HR record instead of a request to the service desk
- I built access packages with Microsoft Entra entitlement management, so access is requested, approved and time limited
- I set up access reviews, so access is checked on a schedule instead of when someone remembers
- I used Privileged Identity Management for the privileged roles in the same design (project 19 covers that part)

Not in this folder: any customer tenant, user, group, application or HR system, the approver and reviewer lists, licence details, real review results, and any figures from the engagements. The packages, departments, durations and sample people are examples.

## What it builds

- `config/lifecycle-standard.json`, the standard: three people types, the leaver clock, ten access packages (two baseline, four department, one requested, two sensitive, one guest) with approval, expiry, review frequency, reviewer and incompatible pairs
- `lifecycle_audit.py`, which compares a directory export, access package assignments and review status with the standard (checks `LG-01` to `LG-12`)
- `jml_plan.py`, which reads an HR feed export and gives each joiner, mover and leaver a status (READY, LATE, BLOCKED, HOLD or DONE) with a reason, and can write a dated task list for each row it can act on
- `render_lifecycle.py` and `deploy-lifecycle.sh`, which write the Graph request bodies for the catalog, the access packages, the group each one grants, the pairs nobody may hold together, their assignment policies and five Lifecycle Workflows, and create them after a dry run
- Six KQL queries, six runbooks, three templates and `docs/lifecycle-notes.md`

## Architecture

[![Users and assignments and Access reviews feed Compare lifecycle. Output and review paths show Entitlement inventory and Orphaned access.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 20` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Reconcile against authoritative HR changes before removal.

### Reference design


```mermaid
flowchart LR
    HR[HR system: start, move and leave dates] --> DIR[Entra ID user record: manager, department, dates]
    DIR --> RULE[Package policies with attribute rules]
    DIR --> WF[Lifecycle Workflows: joiner, mover, leaver]
    RULE --> BASE[Baseline and department packages]
    REQ[Person requests a package] --> APR[Approval: manager, sponsor or two stages]
    APR --> RES[Requested and sensitive packages with an end date]
    BASE --> ACC[(Groups, applications, sites and Teams)]
    RES --> ACC
    WF --> ACC
    ACC --> REV[Access reviews: manager, owner or sponsor]
    REV --> ACC
    ACC --> AUD[lifecycle_audit.py and KQL queries]
    AUD -->|bad records go back| HR
```

## Leaver flow

```mermaid
flowchart TD
    A[HR sets the leave date] --> B{Leave date reached?}
    B -->|no| A
    B -->|yes| C[Disable the account]
    C --> D[Revoke refresh tokens]
    D --> E[Cancel pending requests and remove all packages, groups and Teams]
    E --> F[Remove privileged roles through PIM]
    F --> G[Day 30: remove licences]
    G --> H{Owns groups, sites or apps, or has direct reports?}
    H -->|yes| I[Transfer ownership and name a new manager]
    I --> H
    H -->|no| J[Day 90: delete the account]
    C --> K[Query: any sign-in after the leave date?]
    K -->|yes| L[Treat as an incident, project 24]
```

## Use

Run the checkers on the sample data first. They need only Python 3:

```bash
./scripts/run-sample-checks.sh
```

That runs the three commands below with a fixed date so the output repeats. The first two exit 1 because the sample data holds deliberate problems:

```bash
T=2026-12-01
python3 scripts/lifecycle_audit.py config/lifecycle-standard.json data/users.sample.json data/assignments.sample.json data/access-reviews.sample.json --today $T
python3 scripts/jml_plan.py config/lifecycle-standard.json data/hr-feed.sample.csv data/users.sample.json data/assignments.sample.json --today $T
python3 scripts/render_lifecycle.py config/lifecycle-standard.json config/params.example.json --out build --today $T
```

The sample organisation is made up and "as found": a sales leaver who is still enabled and signed in four days after leaving, a contractor with no end date, a finance analyst who holds both the payment and the approval package, a mover who still holds the old team's package, guests with no sponsor or no activity, and an access package nobody has reviewed. The HR feed has five joiners, three movers and three leavers, some of them with faults.

### Deploy to a tenant

Use a lab tenant first. The tenant needs Microsoft Entra ID Governance licences.

```bash
az login
cp config/params.example.json params.json      # put your group IDs in this copy, never commit it
python3 scripts/render_lifecycle.py config/lifecycle-standard.json params.json --out build
./scripts/deploy-lifecycle.sh build             # dry run, calls nothing
./scripts/deploy-lifecycle.sh build --apply     # creates the catalog, packages, groups, policies and workflows
```

The signed-in identity needs consent for `EntitlementManagement.ReadWrite.All` and `LifecycleWorkflows.ReadWrite.All`, and an administrator role for each (Identity Governance Administrator and Lifecycle Workflows Administrator).

Production behaviour is the default wherever it cannot break a lab. A package that needs approval stops the render when its approver group is missing. With `--lab` the renderer switches approval off for those packages instead, writes a `LAB` marker into the build and carries on, so a lab with one person can still try the whole flow. Workflows are rendered with scheduling off, so they run on demand first and nothing disables an account until you test it. `--schedule` renders them with scheduling on. A build made from the example IDs carries an `EXAMPLE_IDS` marker and `deploy-lifecycle.sh` refuses to apply it. The apply step also refuses to run when a catalog with the same name already exists.

Each package grants membership of one group. Put the group's ID next to the package in `package_groups`, and give the group access to the site or application. The render stops when a package has no group, because it would grant nothing (`--lab` continues and says so). Pairs in `incompatible_with` are set in Entra ID in both directions, so a person who holds one package cannot request the other. That does not stop an administrator from assigning both directly, which is why `lifecycle_audit.py` still checks for it.

### Plan one week of HR events

```bash
python3 scripts/jml_plan.py config/lifecycle-standard.json hr/feed.csv exports/users.json exports/assignments.json --emit tasks
```

`--emit` writes one JSON task list for each row it can act on, with a due date on every task. Nothing is sent anywhere.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 20: Define the standard, Audit what exists today, Deploy to a lab, test on demand, Run joiners and movers from the HR feed, Switch on leavers, guests and contractors, Review and run it week to week" width="100%"></p>

#### Step 1. Define the standard

Follow `runbooks/01-define-the-standard.md`. Write the people types, the package list with owners, approvals, expiry and review frequency, and agree the HR feed columns. Record each package in `templates/access-package-record.md`.

```bash
python3 -m json.tool config/lifecycle-standard.json > /dev/null
```

**Done when:** every package has an owner, an approval, an expiry, a review frequency and a reviewer, and HR has agreed the feed.

#### Step 2. Audit what exists today

Export users, access package assignments and review status, then run the audit. Keep the output as the "before" record.

```bash
python3 scripts/lifecycle_audit.py config/lifecycle-standard.json exports/users.json exports/assignments.json exports/reviews.json
```

**Done when:** the output is saved and every CRITICAL and HIGH finding has an owner.

#### Step 3. Deploy to a lab, test on demand

Follow `runbooks/02-deploy-packages-and-workflows.md`. Put your group IDs in a copy of `config/params.example.json`, render, read the dry run, apply and run each workflow once on a test account.

```bash
cp config/params.example.json params.json
python3 scripts/render_lifecycle.py config/lifecycle-standard.json params.json --out build
./scripts/deploy-lifecycle.sh build
./scripts/deploy-lifecycle.sh build --apply
```

**Done when:** each package has a test assignment that worked and each workflow ran once on demand with the result checked.

#### Step 4. Run joiners and movers from the HR feed

Follow `runbooks/03-joiner-and-mover.md`. Send the reason for every BLOCKED row back to HR and name new managers for HOLD rows before the move.

```bash
python3 scripts/jml_plan.py config/lifecycle-standard.json hr/feed.csv exports/users.json exports/assignments.json --emit tasks
```

**Done when:** no BLOCKED or HOLD row is older than a week and the audit shows no `LG-03` or `LG-07` finding.

#### Step 5. Switch on leavers, guests and contractors

Follow `runbooks/04-leaver.md` and `runbooks/05-guests-and-contractors.md`. Load the `Leavers` watchlist, render again with scheduling on and update the workflows.

```bash
python3 scripts/render_lifecycle.py config/lifecycle-standard.json params.json --out build --schedule
```

**Done when:** the audit shows no `LG-01`, `LG-02`, `LG-04`, `LG-05` or `LG-06` finding and the leaver queries return nothing for people who left more than a day ago.

#### Step 6. Review and run it week to week

Follow `runbooks/06-reviews-and-weekly-run.md`. Record each review in `templates/quarterly-review-record.md`, run the audit weekly and keep the exception register.

```bash
python3 scripts/lifecycle_audit.py config/lifecycle-standard.json exports/users.json exports/assignments.json exports/reviews.json
```

**Done when:** the weekly run takes under an hour and leaves no finding without an owner.

<!-- rollout:end -->

## Verify

Run the checkers on the sample data. These are the real outputs, with the clock fixed to 2026-12-01.

The audit of the sample directory against the standard:

```text
SEVERITY  CHECK  TARGET                                             DETAIL
--------  -----  -------------------------------------------------  -----------------------------------------------------------------------------------------------------------------
CRITICAL  LG-01  kai.mendez@contoso.example                         still enabled 11 days after the leave date 2026-11-20, last sign-in 2026-11-24 is after it
HIGH      LG-02  kai.mendez@contoso.example                         left on 2026-11-20 and still holds 3 access package assignment(s): app-erp-finance, baseline-employee, dept-sales
HIGH      LG-04  cole.baines@contoso.example                        contractor has no end date
HIGH      LG-08  jo.becker@contoso.example                          holds incompatible packages app-erp-approver and app-erp-finance
MEDIUM    LG-03  sam.ortiz@contoso.example                          moved to Sales and still holds dept-engineering (15 days after the move, grace 14)
MEDIUM    LG-04  dev.yamada@contoso.example                         contractor term is 360 days, standard 180
MEDIUM    LG-05  vendor.kim_tailspin.example#EXT#@contoso.example   guest has no sponsor
MEDIUM    LG-06  old.partner_litware.example#EXT#@contoso.example   guest never signed in, created 320 days ago
MEDIUM    LG-06  vendor.kim_tailspin.example#EXT#@contoso.example   guest inactive for 182 days, standard 90
MEDIUM    LG-07  temp.ops@contoso.example                           account has no manager, so reviews and approvals have nobody to ask
MEDIUM    LG-09  dana.wu@contoso.example                            app-erp-finance runs 425 days, standard 180
MEDIUM    LG-09  jo.becker@contoso.example                          app-erp-approver has no end date, standard 90 days
MEDIUM    LG-09  vendor.kim_tailspin.example#EXT#@contoso.example   guest-project-collab runs 110 days, standard 90
MEDIUM    LG-10  app-erp-approver                                   last review 183 days ago, frequency 90
MEDIUM    LG-10  guest-project-collab                               no access review
MEDIUM    LG-11  lost.user@contoso.example                          dept-finance assigned to an account that is not in the directory
LOW       LG-06  pending.guest_adatum.example#EXT#@contoso.example  invitation pending for 72 days, standard 30
LOW       LG-10  baseline-contractor                                last review only 62% decided, 3 left
LOW       LG-12  hana.ito@contoso.example                           disabled leaver still licensed 47 days after the leave date, standard 30

19 finding(s): 1 critical, 3 high, 12 medium, 3 low
```

The HR feed plan:

```text
DATE        EVENT   USER                         STATUS   NOTE
----------  ------  ---------------------------  -------  -------------------------------------------------------------------------------------------------------------------
2026-11-13  leaver  ivan.petrov@contoso.example  DONE     disabled, no packages left. Licences go 2026-12-13, delete 2027-02-11
2026-11-16  mover   sam.ortiz@contoso.example    READY    dept-sales by rule; dept-engineering is 1 day(s) past its grace period, remove it now
2026-11-20  leaver  kai.mendez@contoso.example   LATE     still enabled 11 day(s) after the leave date, run today
2026-12-07  joiner  ben.ward@contoso.example     READY    baseline and dept-sales by rule
2026-12-07  joiner  iris.cole@contoso.example    BLOCKED  contractor term 297 days, standard 180
2026-12-07  joiner  mia.chen@contoso.example     READY    baseline and dept-finance by rule
2026-12-07  joiner  tom.vega@contoso.example     BLOCKED  HR record has no end_date
2026-12-08  mover   dana.wu@contoso.example      READY    dept-hr by rule; dept-finance ends 2026-12-22; re-approve app-erp-finance
2026-12-14  joiner  lena.fox@contoso.example     BLOCKED  HR record has no manager
2026-12-14  mover   priya.nair@contoso.example   HOLD     3 direct report(s), name their new manager before the move
2026-12-18  leaver  ruth.sato@contoso.example    READY    disable on 2026-12-18; holds Exchange Administrator (eligible); before delete: transfer owns group: Finance Reports

5 ready, 1 late, 3 blocked, 1 hold, 1 done
```

The renderer, and the first lines of the deploy script dry run:

```text
rendered catalog, 10 access package(s) with groups and policies, 2 incompatible rule(s) and 5 workflow(s) into build
note: params still hold the example IDs, the build cannot be applied
note: workflows are rendered with scheduling off, run them on demand first (runbook 02)
dry run: POST https://graph.microsoft.com/v1.0/identityGovernance/entitlementManagement/catalogs  <- catalog.json (Contoso access catalog)
dry run: POST https://graph.microsoft.com/v1.0/identityGovernance/entitlementManagement/accessPackages  <- packages/baseline-employee/package.json (Baseline for employees)
dry run: POST https://graph.microsoft.com/v1.0/identityGovernance/entitlementManagement/resourceRequests, then accessPackages/{id}/resourceRoleScopes  <- packages/baseline-employee/resource.json (member of group 00000000-0000-0000-0000-000000000101)
dry run: POST https://graph.microsoft.com/v1.0/identityGovernance/entitlementManagement/assignmentPolicies  <- packages/baseline-employee/policy.json
```

Every row has a reason. The sales leaver who signed in after leaving is the one critical finding and is also the LATE row in the plan: the account is still enabled eleven days after the leave date. The finance analyst with both ERP packages is a separation of duties finding, and the approval package also has no end date. The two blocked contractor joiners show the same rules before the account exists: one has no end date and the other has a 297 day term against a 180 day limit. The mover who holds the old team's package is one day past the 14 day grace period. The manager who is moving to another department has three direct reports, so that row is on hold until HR names their new manager. A leaver is never on hold: the leaver who owns a group is READY, and the note says the ownership must move before the delete.

After a lab deploy, compare the tenant results with the expected output below. These examples use synthetic data.

```bash
az rest --method get --url "https://graph.microsoft.com/v1.0/identityGovernance/entitlementManagement/accessPackages" --query "value[].displayName" --output tsv
az rest --method get --url "https://graph.microsoft.com/v1.0/identityGovernance/lifecycleWorkflows/workflows" --query "value[].{name:displayName,category:category,scheduled:isSchedulingEnabled}" --output table
```

You should see ten access packages and five workflows, all with `scheduled` false until you render again with `--schedule`. Assign one department package to a test user, move the test user to another department and confirm the old package ends after the grace period.

## Folder contents

| Path | What it is |
|---|---|
| `config/lifecycle-standard.json` | The standard: people types, leaver clock, department map and ten access packages |
| `config/params.example.json` | The group IDs and the workflow scope rule the renderer needs, with placeholder values |
| `data/` | Synthetic users, access package assignments, review status and an HR feed |
| `scripts/lifecycle_audit.py` | Directory, assignment and review checks `LG-01` to `LG-12` |
| `scripts/jml_plan.py` | HR feed planner with status per row and optional task lists |
| `scripts/render_lifecycle.py` | Graph bodies for the catalog, packages, their groups, policies and workflows, lab mode and markers |
| `scripts/deploy-lifecycle.sh` | Dry run by default, creates everything through `az rest` |
| `scripts/lifelib.py` | Shared helpers |
| `scripts/run-sample-checks.sh` | Runs everything on the sample data |
| `queries/` | KQL for sign-ins and re-enables after the leave date, department changes, access package requests, guest activity and workflow runs |
| `runbooks/` | Standard, deploy, joiner and mover, leaver, guests and contractors, reviews and the weekly run |
| `templates/` | Access package record, leaver record, review record and exception register |
| `docs/lifecycle-notes.md` | Gotchas: licences, the HR source, manager attribute, grace periods, delete limits |

## Design decisions

| Decision | Reason |
|---|---|
| One standard file that the audit, the planner and the renderer all read | The design, the check and the tenant cannot drift apart without a diff showing it. |
| Baseline and department access by rule, everything else by request | Rules cover the common case without a ticket. Requests carry an owner, an approval and an end date, which is what an auditor asks for. |
| Mover grace period for the old department package | Work in progress is not cut off on the move date. The audit flags it once the grace period is over. |
| Requested and sensitive packages are not carried over on a move | A move is the moment to ask again. The new manager is told, and the plan lists what to re-approve. |
| A leaver is never put on hold | Disabling and removing access wait for nothing. Owned objects and direct reports only block the delete. |
| The leave date workflow removes every package at once, not through the grace period | The department rule would keep access for the mover grace period. A leaver must not get it. |
| Day 0, day 30 and day 90 as three separate workflows | Each step is small, can be tested alone and can be switched off without touching the others. |
| Workflows rendered with scheduling off | A workflow that disables and deletes accounts must run on a test account first. |
| Separation of duties as a list of incompatible packages | The rule is simple, visible and owned by the business, not hidden in an approver's memory. Entra ID blocks the request and the audit catches direct assignments. |
| Guests need a sponsor and show up in the audit | A guest with nobody behind them is the one nobody reviews. |
| Tools read exports, not live APIs | They run anywhere, they are testable on sample data and the export is evidence you can keep. |
| Graph bodies, not Terraform | Packages and workflows are created once and changed rarely, and the standard file is the source of truth. Project 17 holds the Terraform baseline for the policies around it. |

## Checklist

- [ ] Every person type has the attributes an account needs before it is created, and HR owns the fix when one is missing
- [ ] Every package has an owner, an approval, a longest assignment, a review frequency and a reviewer
- [ ] Pairs that must not be held together are listed, and `lifecycle_audit.py` shows no `LG-08`
- [ ] Each workflow ran once on demand against a test account before it was scheduled
- [ ] The audit shows no `LG-01` or `LG-02` finding, and leavers have no sign-in after the leave date
- [ ] No contractor without an end date, and none past the term limit (`LG-04`)
- [ ] Every guest has a sponsor and has signed in within the limit (`LG-05`, `LG-06`)
- [ ] Every package in use has a review inside its frequency, with most decisions made (`LG-10`)
- [ ] Break-glass and service accounts are outside every workflow scope rule
- [ ] Privileged roles are held through PIM, and a leaver loses them there (project 19)
- [ ] A person other than the author has read the audit and the plan output at least once

## Going further

- Feed the audit output into the identity posture assessment (project 25) and the audit evidence pack (project 37).
- Add detections for a re-enabled leaver and for a sign-in after the leave date to Sentinel (project 24). The two queries are the starting point.
- Move application access that today is a group into an application role on the package, and provision it with SCIM (project 21).
- Add custom task extensions for steps outside Entra ID, such as a ticket for the device return or a call to the mailbox owner.
- Add a second sponsor for guest packages that touch sensitive sites.
- Run `lifecycle_audit.py` on a schedule and open a ticket for each new critical or high finding.
