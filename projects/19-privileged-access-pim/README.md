# 19. Privileged access with PIM

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 19: Privileged access with PIM. Eligible roles across Entra ID, Azure and Microsoft 365, with approval, short activation windows, reviews and separate admin accounts" width="100%"></p>

A kit for taking standing administrator access down to eligible roles that need approval, a reason and a short window, across Microsoft Entra ID, Azure and Microsoft 365. It holds a role standard with three tiers, a renderer and dry-run-first deploy script for Microsoft Entra role settings and access reviews, three Python tools that audit assignments, review activation history and plan the conversion one administrator at a time, KQL queries, six runbooks and three record templates.

All names, IDs and data in this folder are placeholders or synthetic. Nothing here comes from a real customer, and the group IDs in `config/params.example.json` are examples that the deploy script refuses to apply. Terraform, Bicep and PowerShell are not used. The three Python tools and the rule renderer were run on the sample data and their real output is in the Verify section, the JSON files were parsed, and the shell scripts passed `bash -n`. The deploy script was run in dry run mode only. The Microsoft Graph and Azure Resource Manager calls, the KQL queries and the PIM and access review steps were not run against a tenant. The request and rule bodies follow the Microsoft Learn reference for the PIM and access review APIs, but field names and the policy lookup filter should be checked against your own tenant. The role template IDs are the published built-in IDs, confirm them before use. Test in a lab tenant before any change reaches a production role.

## Overview

Standing administrator access is the quiet risk in most tenants. People keep Global Administrator, Exchange Administrator or Owner on a subscription all day, often on the same account that reads their mail. Nobody reviews the list, so it only grows. Role settings drift: a window that was four hours becomes twelve, a justification field gets switched off, and the one approver goes on leave so a fix waits. In Azure the same roles sit on a different screen, so the review covers Entra ID and misses the subscriptions.

This project treats it as one standard for all three places. Every controlled role gets a tier. The tier sets the activation window, whether approval is needed and by how many people, whether a justification, a ticket and MFA or an authentication context are required, how long an assignment can stay eligible, and how often it is reviewed. An audit compares the real tenant with that standard and lists each gap with a severity. A planner turns permanent active assignments into an ordered list of conversions and refuses to schedule one when a tier 0 administrator has no phishing-resistant sign-in, when the only approver is the same person, or when nobody else could do the job. A review of activation history finds tickets that were skipped, activations at night with no incident, approvals given in a minute and eligible roles nobody uses.

### At a glance

| | |
|---|---|
| **Scenario** | Administrators hold roles all day on their everyday accounts, across Entra ID, Azure and Microsoft 365, nobody reviews the list, and you have to cut the standing access without leaving a role that nobody can activate. |
| **Use it when** | You move administrators to eligible roles, set one standard for role settings, run access reviews for privileged roles, or need evidence for an audit that standing privilege is controlled. |
| **Look elsewhere when** | You need the Conditional Access policies that protect the admin sign-in (project 18), the whole identity model for staff, guests and workloads (project 17), joiner, mover and leaver flows and access packages (project 20), standing permissions held by applications (project 23), or a findings report for a tenant you do not own (project 25). |
| **You get** | A role standard in `config/catalog.json`, a rule and access review renderer, a dry-run-first deploy script, three Python tools that run on sample data, seven KQL queries, six runbooks, three templates and a note on role setting gotchas. |
| **Main tools** | Microsoft Entra Privileged Identity Management (role settings, eligible assignments, approval), Azure role assignments in PIM, access reviews, Microsoft Graph and Azure Resource Manager through `az rest`, KQL in Log Analytics and Sentinel, Python 3, Bash |
| **Effort** | A day to run the checks and deploy settings to a lab, a few days for each group of administrators to convert, and one full review cycle (90 days for tier 0) before you can call it steady state. |

## Where it is used

- Banking and finance teams that must show auditors that nobody holds an administrator role without a reason, an approval and an end date
- Healthcare and legal firms where a small IT team holds broad rights over mail and files and has to prove access to that data is controlled
- Managed service providers that apply the same role standard to many customer tenants and subscriptions and need one list of exceptions
- Education and hospitality organisations with shared administrator accounts and a lot of staff turnover, where nobody knows who still holds a role

## My work on this

This folder is a generic rebuild. The real work covered:

- Cutting standing admin access across Entra ID, Azure and Microsoft 365 with PIM eligible assignments
- Approval and justification on activation, with activation limits per role
- Access reviews for the privileged roles
- Separate admin accounts for administrators

Not in this folder: any customer tenant, user, group or role assignment, the approver and reviewer lists, licence details, real approval timings, and any figures from the engagements. The tiers, limits and sample administrators are examples.

## What it builds

- `config/catalog.json`, the standard: three tiers and fifteen roles (eleven Microsoft Entra roles and four Azure roles) with the window, approval, approver count, justification, ticket, MFA or authentication context, eligibility length, review frequency and reviewer count for each tier
- `pim_audit.py`, which compares assignments, role settings, access reviews and admin accounts with the standard (checks `PA-01` to `PA-11`)
- `activation_review.py`, which reads activation history and flags missing tickets, off-hours use, approvals by the requester, weak reasons, heavy use and eligible roles nobody uses (`AR-01` to `AR-07`)
- `conversion_plan.py`, which orders the move from permanent active to eligible, marks each row READY, BLOCKED, HOLD or REPLACE, and can write the eligibility requests for the READY rows
- `render_pim_rules.py` and `deploy-pim-rules.sh`, which write the Graph rule bodies and an access review definition for each Microsoft Entra role, and apply them after a dry run
- Seven KQL queries, six runbooks, three templates and `docs/role-settings-notes.md`

## Architecture

[![Role assignments and Review catalog feed Check eligibility. Output and review paths show Privilege register and Stale review.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 19` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Confirm reviewer independence and collect approval history.

### Reference design


```mermaid
flowchart TB
    subgraph People[People]
      DAILY[Everyday account: mail and documents, no roles]
      ADM[Dedicated cloud-only admin account, phishing-resistant sign-in]
      BG[Two break-glass accounts, permanent Global Administrator]
    end
    subgraph PIM[Privileged Identity Management]
      ELIG[Eligible assignments with an end date]
      ACT[Activation: justification, ticket, MFA or authentication context, window]
      APR[Approval by a group of two or more, tier 0 only]
    end
    subgraph Planes[Where the role applies]
      ENTRA[Microsoft Entra roles and Microsoft 365 admin roles]
      AZ[Azure roles on management groups and subscriptions]
    end
    DAILY -. holds no role .-> ADM
    ADM --> ELIG --> ACT --> APR
    ACT --> ENTRA
    ACT --> AZ
    BG --> ENTRA
    ENTRA --> LOGS[(Audit and activity logs)]
    AZ --> LOGS
    LOGS --> AUD[pim_audit.py and activation_review.py]
    AUD --> REV[Access reviews, two reviewers per role]
    REV --> ELIG
```

## Conversion flow

```mermaid
flowchart LR
    A[Export assignments and role settings] --> B[conversion_plan.py]
    B --> C{Status of the next row}
    C -->|BLOCKED| D[Fix the account: dedicated, phishing-resistant sign-in]
    C -->|HOLD| E[Add a second holder or approver, export the settings]
    C -->|REPLACE| F[Narrow the workload identity permission]
    C -->|READY| G[Create the eligible assignment]
    D --> B
    E --> B
    G --> H[Administrator activates the role and does a real task]
    H --> I{Activation worked?}
    I -->|no| J[Fix settings, keep the permanent assignment]
    J --> H
    I -->|yes| K[Remove the permanent assignment, fill in the record]
    K --> L{More READY rows?}
    L -->|yes| B
    L -->|no| M[Weekly activation review, quarterly access reviews]
```

## Use

Run the checkers on the sample data first. They need only Python 3:

```bash
./scripts/run-sample-checks.sh
```

That runs the four commands below with a fixed date so the output repeats. The first three exit 1 because the sample data holds deliberate problems:

```bash
T=2026-11-25
A="data/entra-assignments.sample.json data/azure-assignments.sample.json"
python3 scripts/pim_audit.py config/catalog.json data/admin-accounts.sample.json data/role-settings.sample.json data/access-reviews.sample.json --assignments $A --today $T
python3 scripts/activation_review.py config/catalog.json data/activations.sample.json --assignments $A --today $T
python3 scripts/conversion_plan.py config/catalog.json data/admin-accounts.sample.json data/role-settings.sample.json --assignments $A --today $T
python3 scripts/render_pim_rules.py config/catalog.json config/params.example.json --out build --today 2026-12-01
```

The sample tenant is made up and "as found": one administrator holds Global Administrator and Owner on a management group all day, one admin account is synced from on-premises, a daily account holds Privileged Role Administrator, one break-glass account has never signed in, and Exchange Administrator allows twelve hour windows with no justification.

### Deploy role settings to a tenant

Use a lab tenant, or one low-risk role, first. A default render for tier 0 needs an approver group, and a deploy changes live role settings.

```bash
az login
cp config/params.example.json params.json      # put your group IDs in this copy, never commit it
python3 scripts/render_pim_rules.py config/catalog.json params.json --out build
./scripts/deploy-pim-rules.sh build            # dry run, calls nothing
./scripts/deploy-pim-rules.sh build --apply    # looks up each role policy and patches its rules
```

The signed-in identity needs `RoleManagementPolicy.ReadWrite.Directory`, and the Privileged Role Administrator role to use it. Creating the access reviews also needs `AccessReview.ReadWrite.All`.

Production behaviour is the default wherever it cannot break a lab. Tier 0 needs approval, two approvers, a ticket and an authentication context or MFA, permanent active assignments are refused for every role except Global Administrator, and a missing approver group stops the render instead of weakening the standard. Without an approver group the renderer stops. With `--lab` it switches approval off for that tier, writes a `LAB` marker into the build and carries on, so a lab with one person can still try the whole flow. A build made from the example IDs carries an `EXAMPLE_IDS` marker and `deploy-pim-rules.sh` refuses to apply it.

Azure resource role settings are not rendered. Set them in the portal or through Azure Resource Manager, export them, and let `pim_audit.py` compare them with the catalog (runbook 3).

### Convert one administrator

```bash
python3 scripts/conversion_plan.py config/catalog.json exports/admin-accounts.json exports/role-settings.json \
  --assignments exports/entra-assignments.json exports/azure-assignments.json --emit requests
```

`--emit` writes one eligibility request per READY row, with a placeholder object ID you must replace. Nothing is sent. Runbook 4 has the commands.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 19: Inventory the roles and set tiers, Prepare admin and break-glass accounts, Set the role settings, Convert to eligible, one admin at a time, Review access on a schedule, Run it week to week" width="100%"></p>

#### Step 1. Inventory the roles and set tiers

Follow `runbooks/01-inventory-and-tier-roles.md`. Export the assignments, put every controlled role in `config/catalog.json` with a tier and run the audit. Keep the output as the "before" record.

```bash
python3 scripts/pim_audit.py config/catalog.json exports/admin-accounts.json exports/role-settings.json exports/access-reviews.json --assignments exports/entra-assignments.json exports/azure-assignments.json
```

**Done when:** every privileged role is in the catalog or listed as out of scope, and the "before" output is saved.

#### Step 2. Prepare admin and break-glass accounts

Follow `runbooks/02-prepare-admin-accounts.md`. Create one cloud-only admin account per administrator, register a security key or Windows Hello, and test the two break-glass accounts. Record the test in `templates/emergency-access-test.md`.

```bash
python3 scripts/pim_audit.py config/catalog.json exports/admin-accounts.json exports/role-settings.json exports/access-reviews.json --assignments exports/entra-assignments.json exports/azure-assignments.json
```

**Done when:** the audit shows no `PA-07`, `PA-08` or `PA-09` finding.

#### Step 3. Set the role settings

Follow `runbooks/03-set-role-settings.md`. Put your group IDs in a copy of `config/params.example.json`, render the rules, look at the dry run and apply one tier 2 role first.

```bash
cp config/params.example.json params.json
python3 scripts/render_pim_rules.py config/catalog.json params.json --out build
./scripts/deploy-pim-rules.sh build
./scripts/deploy-pim-rules.sh build --apply
```

**Done when:** the audit shows no `PA-04` or `PA-05` finding and one activation per tier has been tested by a person.

#### Step 4. Convert to eligible, one admin at a time

Follow `runbooks/04-convert-to-eligible.md`. Work through the READY rows in order. After each conversion the administrator activates the role and does a real task before the old assignment is removed.

```bash
python3 scripts/conversion_plan.py config/catalog.json exports/admin-accounts.json exports/role-settings.json --assignments exports/entra-assignments.json exports/azure-assignments.json --emit requests
```

**Done when:** the plan shows no READY row and the only permanent active assignments are the break-glass accounts.

#### Step 5. Review access on a schedule

Follow `runbooks/05-access-reviews.md`. Create one review per role from the rendered `review.json` files and record each completed review in `templates/privileged-access-review.md`.

```bash
az rest --method post --url "https://graph.microsoft.com/v1.0/identityGovernance/accessReviews/definitions" --headers "Content-Type=application/json" --body @build/global-administrator/review.json
```

**Done when:** the audit shows no `PA-06` finding.

#### Step 6. Run it week to week

Follow `runbooks/06-run-and-monitor.md`. Review activations weekly, load the queries in `queries/` as alerts and test the break-glass accounts every quarter.

```bash
python3 scripts/activation_review.py config/catalog.json exports/activations.json --assignments exports/entra-assignments.json exports/azure-assignments.json
```

**Done when:** the weekly run takes under an hour and leaves no finding without an owner.

<!-- rollout:end -->

## Verify

Run the checkers on the sample data. These are the real outputs, with the clock fixed where a date matters.

The audit of the sample tenant against the standard:

```text
SEVERITY  CHECK  TARGET                                                 DETAIL
--------  -----  -----------------------------------------------------  --------------------------------------------------------------------------------------------------
CRITICAL  PA-01  admin.sam@contoso.example                              permanent active Global Administrator
CRITICAL  PA-01  admin.sam@contoso.example                              permanent active Owner (Azure, contoso-root)
HIGH      PA-02  admin.lee@contoso.example                              permanent active SharePoint Administrator
HIGH      PA-02  admin.omar@contoso.example                             permanent active Security Administrator
HIGH      PA-02  platform.team                                          permanent active Contributor (Azure, subscription ...a001)
HIGH      PA-04  Teams Administrator                                    no role settings found in the export
HIGH      PA-06  User Access Administrator (Azure, contoso-root)        no access review
HIGH      PA-07  admin.dana@contoso.example                             admin account for Global Administrator is not a clean cloud-only account (synced from on-premises)
HIGH      PA-07  j.morgan@contoso.example                               holds Privileged Role Administrator on an account that is not a dedicated admin account
HIGH      PA-09  breakglass02@contoso.example                           never signed in, the account is untested
MEDIUM    PA-03  admin.kim@contoso.example                              eligible Key Vault Administrator (Azure, subscription ...a001) has no end date
MEDIUM    PA-03  j.morgan@contoso.example                               eligible Privileged Role Administrator has no end date
MEDIUM    PA-05  Exchange Administrator                                 activation does not require justification
MEDIUM    PA-05  Exchange Administrator                                 activation window 12h, standard 8h
MEDIUM    PA-05  Privileged Role Administrator                          activation window 8h, standard 4h
MEDIUM    PA-05  Privileged Role Administrator                          approval needed, 1 approver(s), minimum 2
MEDIUM    PA-05  Privileged Role Administrator                          no authentication context on activation
MEDIUM    PA-05  SharePoint Administrator                               activation does not require MFA
MEDIUM    PA-05  SharePoint Administrator                               settings allow a permanent active assignment
MEDIUM    PA-05  User Access Administrator (Azure, contoso-root)        approval needed, 1 approver(s), minimum 2
MEDIUM    PA-06  Key Vault Administrator (Azure, subscription ...a001)  no access review
MEDIUM    PA-06  Privileged Role Administrator                          last review 207 days ago, frequency 90
MEDIUM    PA-06  Teams Administrator                                    no access review
MEDIUM    PA-08  admin.dana@contoso.example                             no phishing-resistant method registered (authenticator-push)
MEDIUM    PA-08  admin.sam@contoso.example                              no phishing-resistant method registered (authenticator-push)
MEDIUM    PA-08  j.morgan@contoso.example                               no phishing-resistant method registered (authenticator-push)
MEDIUM    PA-10  Global Administrator                                   6 holders (eligible or active), limit 5
MEDIUM    PA-11  automation-app                                         workload identity holds User Administrator permanently
MEDIUM    PA-11  devops-pipeline                                        workload identity holds Contributor (Azure, subscription ...a001) permanently
LOW       PA-03  admin.omar@contoso.example                             eligible Global Administrator runs 309 more days, limit 180
LOW       PA-05  Exchange Administrator                                 eligibility length no limit, standard 365 days
LOW       PA-05  Key Vault Administrator (Azure, subscription ...a001)  eligibility length no limit, standard 365 days
LOW       PA-06  Owner (Azure, contoso-root)                            1 reviewer(s), standard 2
LOW       PA-06  Privileged Role Administrator                          1 reviewer(s), standard 2

34 finding(s): 2 critical, 8 high, 19 medium, 5 low
```

The activation review:

```text
ROLE                              PLANE  TIER   ACTIVATIONS  PEOPLE  MEDIAN WINDOW  WITH TICKET
--------------------------------  -----  -----  -----------  ------  -------------  -----------
Exchange Administrator            entra  tier1  9            1       2h             0
Global Administrator              entra  tier0  4            1       2h             4
Contributor                       azure  tier1  3            1       6h             3
Conditional Access Administrator  entra  tier0  3            1       2h             2
User Administrator                entra  tier1  3            1       2h             0
Owner                             azure  tier0  2            1       1.5h           2
Intune Administrator              entra  tier1  2            1       7h             0
Privileged Role Administrator     entra  tier0  2            1       3.5h           2
Security Administrator            entra  tier1  2            1       2.5h           1

SEVERITY  CHECK  TARGET                                        DETAIL
--------  -----  --------------------------------------------  -----------------------------------------------------------------------------------------
HIGH      AR-03  admin.omar@contoso.example 2026-10-29 09:40   Intune Administrator requested 10h, standard 8h
HIGH      AR-04  admin.kim@contoso.example 2026-10-01 09:00    Privileged Role Administrator approved by the requester
MEDIUM    AR-01  admin.priya@contoso.example 2026-10-08 11:20  Conditional Access Administrator activated with no ticket
MEDIUM    AR-02  admin.lee@contoso.example 2026-10-04 03:10    User Administrator activated outside business hours with no INC ticket
LOW       AR-04  admin.kim@contoso.example 2026-11-03 09:15    Privileged Role Administrator approved after 1 minute(s)
LOW       AR-05  admin.sam@contoso.example                     Exchange Administrator justification is 'fix' on 9 activation(s)
LOW       AR-06  admin.sam@contoso.example                     Exchange Administrator activated 9 times
LOW       AR-07  admin.dana@contoso.example                    eligible Global Administrator never activated in 91 days
LOW       AR-07  admin.kim@contoso.example                     eligible Conditional Access Administrator never activated in 91 days
LOW       AR-07  admin.kim@contoso.example                     eligible Key Vault Administrator (Azure, subscription ...a001) never activated in 91 days
LOW       AR-07  admin.lee@contoso.example                     eligible Teams Administrator never activated in 91 days
LOW       AR-07  admin.omar@contoso.example                    eligible Global Administrator never activated in 91 days
LOW       AR-07  admin.priya@contoso.example                   eligible User Access Administrator (Azure, contoso-root) never activated in 91 days
LOW       AR-07  j.morgan@contoso.example                      eligible Privileged Role Administrator never activated in 91 days

14 finding(s): 2 high, 2 medium, 10 low
```

The conversion plan:

```text
ORDER  TIER   PRINCIPAL                   ROLE                                       STATUS   NOTE
-----  -----  --------------------------  -----------------------------------------  -------  ---------------------------------------------------------------
-      tier1  admin.lee@contoso.example   SharePoint Administrator                   HOLD     only holder of this role, make a second person eligible first
1      tier1  admin.omar@contoso.example  Security Administrator                     READY    eligible for 365 days, then renew through the review
-      tier1  automation-app              User Administrator                         REPLACE  workload identity: use the narrowest permission, see project 23
-      tier1  devops-pipeline             Contributor (Azure, subscription ...a001)  REPLACE  workload identity: use the narrowest permission, see project 23
2      tier1  platform.team               Contributor (Azure, subscription ...a001)  READY    eligible for 365 days, then renew through the review
-      tier0  admin.sam@contoso.example   Global Administrator                       BLOCKED  no phishing-resistant method registered
-      tier0  admin.sam@contoso.example   Owner (Azure, contoso-root)                BLOCKED  no phishing-resistant method registered

2 ready, 2 blocked, 1 hold, 2 replace
```

The rule renderer and the dry run of the deploy script (the first lines):

```text
rendered 11 Entra role(s) into build, each with its policy rules and an access review definition
note: params still hold the example IDs, the build cannot be applied
not rendered (Azure resource roles, see runbook 03): Owner (Azure, contoso-root), User Access Administrator (Azure, contoso-root), Contributor (Azure, subscription ...a001), Key Vault Administrator (Azure, subscription ...a001)
dry run: 'Conditional Access Administrator' would get 7 rule(s):
  PATCH rules/Approval_EndUser_Assignment
  PATCH rules/AuthenticationContext_EndUser_Assignment
  PATCH rules/Enablement_EndUser_Assignment
  PATCH rules/Expiration_Admin_Assignment
  PATCH rules/Expiration_Admin_Eligibility
  PATCH rules/Expiration_EndUser_Assignment
  PATCH rules/Notification_Admin_EndUser_Assignment
dry run: 'Exchange Administrator' would get 6 rule(s):
  PATCH rules/Approval_EndUser_Assignment
  PATCH rules/Enablement_EndUser_Assignment
  PATCH rules/Expiration_Admin_Assignment
```

Every row has a reason. The sample administrator who holds Global Administrator and Owner all day is critical and cannot be converted yet, because the account has only push notifications and tier 0 needs a phishing-resistant method. The SharePoint administrator is the only holder of that role, so the plan holds the row until a second person is eligible. The two application identities get a REPLACE, because they cannot activate anything. The activation review shows one administrator approving their own request and another activating a tier 0 role with no ticket. Eligible Global Administrator assignments that nobody used in 91 days are the first candidates for the next access review.

After a lab deploy, check the result in the tenant:

```bash
az rest --method get --url "https://graph.microsoft.com/v1.0/policies/roleManagementPolicyAssignments?\$filter=scopeId eq '/' and scopeType eq 'DirectoryRole' and roleDefinitionId eq '62e90394-69f5-4237-9190-012177145e10'&\$expand=policy(\$expand=rules)" --query "value[0].policy.rules[].id" --output tsv
```

You should see the rule IDs `Expiration_EndUser_Assignment`, `Enablement_EndUser_Assignment`, `Approval_EndUser_Assignment` and the others the deploy script patched. Activate the role once as an eligible user and confirm the prompts match the catalog.

## Folder contents

| Path | What it is |
|---|---|
| `config/catalog.json` | The standard: break-glass rules, admin account rules, three tiers and the roles in each |
| `config/params.example.json` | The group IDs and the authentication context claim the renderer needs, with placeholder values |
| `data/` | Synthetic assignments for Entra and Azure, role settings, access reviews, admin accounts and activation history |
| `scripts/pim_audit.py` | Assignment, setting, review, account and break-glass checks |
| `scripts/activation_review.py` | Activation history checks and a summary per role |
| `scripts/conversion_plan.py` | Ordered conversion plan with status per row, optional request files |
| `scripts/render_pim_rules.py` | Graph rule bodies and access review definitions for Entra roles, lab mode and markers |
| `scripts/deploy-pim-rules.sh` | Dry run by default, patches role policy rules through `az rest` |
| `scripts/pimlib.py` | Shared helpers |
| `scripts/run-sample-checks.sh` | Runs everything on the sample data |
| `queries/` | KQL for activations, roles added outside PIM, setting changes, off-hours activations, approval delay, Azure role assignments and break-glass use |
| `runbooks/` | Inventory, admin accounts, role settings, conversion, access reviews, weekly operation |
| `templates/` | Conversion record, privileged access review record, emergency access test and use record |
| `docs/role-settings-notes.md` | Gotchas: break-glass and the Global Administrator policy, context or MFA, approver groups, licences |

## Design decisions

| Decision | Reason |
|---|---|
| One catalog for Entra and Azure roles | Standing access hides in whichever plane the review does not cover. One standard, one audit. |
| Three tiers, not a setting per role | A short list is easier to explain, review and keep. A role can override one value with a written note. |
| Tier 0 needs approval from two people | One approver on leave blocks the fix. The audit checks the count because the policy only holds a group. |
| Global Administrator allows a permanent active assignment in the policy | A role policy cannot exempt one account, and the break-glass accounts must work with no activation. The audit flags every other holder. |
| Authentication context or MFA on tier 0, never both | The activation prompt asks for one or the other. The renderer picks the context when you give a claim value. |
| The planner refuses unsafe conversions | A role that cannot be activated is an outage. It checks the account, the settings, the approvers and a second holder before it says READY. |
| One administrator at a time, activation test before removal | Each conversion proves the path works before the old access goes. |
| Production default, `--lab` as the only way to weaken it | A lab with one person should still run end to end, and the build says so with a marker. |
| Approver group is a parameter, not a name | Real names never enter the repo, and the group can change without a re-render of anything else. |
| Tools read exports, not live APIs | They run anywhere, they are testable on sample data and the export is evidence you can keep. |
| Graph and REST bodies, not Terraform | Role settings and reviews change slowly but the conversion is a sequence of one-off requests. Project 17 holds the Terraform baseline for the policies around it. |

## Checklist

- [ ] Every controlled role is in the catalog with a tier, for Entra and for Azure
- [ ] Each administrator has a dedicated cloud-only account with a phishing-resistant method
- [ ] Two break-glass accounts exist, are excluded from Conditional Access, alert on sign-in and were tested this quarter
- [ ] Tier 0 approver group has two or more people who are not the requesters
- [ ] Role settings match the catalog, `pim_audit.py` shows no `PA-04` or `PA-05`
- [ ] Permanent active assignments are limited to the break-glass accounts
- [ ] Each conversion has a record and an activation test before the old assignment was removed
- [ ] Access review exists for every role, with two reviewers who are not holders
- [ ] Workload identities with standing roles have a plan (project 23)
- [ ] Alerts exist for roles added outside PIM, setting changes and any break-glass sign-in
- [ ] A person other than the author has read the activation review output at least once

## Going further

- Add PIM for Groups for teams that need the same role together, and put the group, not each person, in the role.
- Add a custom role for the one task a person really needs, so a broad built-in role is not held for it.
- Require an authentication context for Azure Owner and User Access Administrator activation (project 18 builds the Conditional Access side).
- Feed the audit and review output into the identity posture assessment (project 25) and the audit evidence pack (project 37).
- Add detections for a privileged role granted outside PIM and for a break-glass sign-in to Sentinel (project 24).
- Run `pim_audit.py` on a schedule and open a ticket for each new critical or high finding.
