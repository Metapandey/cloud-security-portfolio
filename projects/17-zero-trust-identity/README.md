# 17. Zero Trust identity architecture

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 17: Zero Trust identity architecture. Conditional Access, privileged access and workload identity designed as one model, rolled out in report-only mode" width="100%"></p>

A Zero Trust identity design for a Microsoft Entra ID tenant: Conditional Access for administrators, employees, guests and unmanaged devices, privileged access, workload identity and segmentation planned as one model, deployed in report-only mode and enforced one policy at a time. It includes a Terraform stack for the groups and policies, checkers that show where a real tenant differs from the baseline, and a planning tool that replays sign-in scenarios before anyone is affected.

All names, IDs and data in this folder are placeholders or synthetic. Nothing here comes from a real customer. Terraform was not available in the environment that built this, so `terraform fmt` and `terraform validate` were not run here: the HCL was parsed with a Python HCL parser and read through, and this repository's GitHub Actions workflow runs both on the stack (see `docs/terraform-workflow.md` at the repository root). The resource and block names follow the `azuread` provider version 3 documentation as I understand it, so expect small provider fixes on the first plan. Nothing has been planned or applied against a real tenant. The five Python checkers were run on the sample data and their real output is in the Verify section, the JSON files were parsed, the shell script passed `bash -n`, and the export converter was run on a tiny made-up Graph response. The Microsoft Graph calls, the KQL queries and the PIM steps were not run against a tenant, so check field names against your own exports first. Test everything in a lab tenant first.

## Overview

Most tenants arrive at Conditional Access one policy at a time. Someone adds MFA for admins, someone adds a block for a country, a consultant adds a device rule for one app. After two years there are thirty policies, nobody can say which user reaches which app on which device, one policy has a list of named exclusions and none of them excludes the emergency accounts. The first enforced device rule then locks out a contractor, a guest and the break-glass account on the same morning.

This project starts from the opposite end. It writes down who the identities are (employees, contractors, guests, administrators, workloads, emergency accounts), what each one has to prove, from which device and with which privileges, and only then creates policies. Every policy starts in report-only mode and excludes the break-glass group. A review tool turns two weeks of report-only sign-ins into a verdict per policy. Privileged roles move from permanent to eligible on dedicated admin accounts, and applications drop their secrets for managed identities and federated credentials. The checkers measure drift from the design afterwards, so it stays a design and does not decay into policy sprawl.

### At a glance

| | |
|---|---|
| **Scenario** | A tenant has grown policy by policy. You need one identity model that covers admins, staff, guests and unmanaged devices, and a rollout that does not lock anyone out. |
| **Use it when** | You design or redesign identity security, replace ad hoc Conditional Access, prepare for an audit of access controls, or onboard a customer tenant to a standard. |
| **Look elsewhere when** | You only need to stage Conditional Access and privileged access for a specific rollout (use projects 18 and 19), design joiner, mover and leaver flows (project 20), or assess a tenant and report findings (project 25). |
| **You get** | A Terraform stack for personas, break-glass exclusion and up to nine report-only policies, five Python checkers that run on sample data, a Graph export script, KQL queries, six runbooks, three record templates and a one page model. |
| **Main tools** | Terraform (azuread provider), Microsoft Entra Conditional Access, authentication strengths, Entra ID Protection (optional, P2), Privileged Identity Management (runbook), managed identities and federated credentials, Microsoft Graph through `az rest`, KQL in Log Analytics, Python |
| **Effort** | A day to run the checks and deploy to a lab, two weeks of report-only before the first enforcement, then a policy at a time. |

## Where it is used

- Banking and finance teams that must show who can reach what, from which device, and that administrators use phishing-resistant sign-in
- Healthcare and legal firms with contractors, partner guests and personal devices that need web access without a copy of the data
- Hospitality and education organisations with a large mix of staff, seasonal users and shared or unmanaged devices
- Managed service providers and platform teams that apply the same identity baseline to many customer tenants and need one report per tenant

## My work on this

This folder is a generic rebuild. The real work covered:

- Designed Zero Trust identity architecture: Conditional Access for administrators, employees, guests and unmanaged devices, Privileged Identity Management, workload identity and segmentation, as one model instead of separate projects
- Rolled policies out in report-only mode first, and designed the break-glass accounts so enforcement could not lock the tenant
- Redesigned identity for 100+ users

Not in this folder: any customer tenant, group names, policy names, user lists or exclusions, the licences and partner arrangements behind them, real IP ranges and domains, and any figures from the engagements. The thresholds, role list and scenarios are examples.

## What it builds

- A baseline file with the persona groups, the break-glass group, the admin roles, report-only limits, privilege limits and workload limits
- A Terraform stack: five persona groups (employees, contractors, admin accounts, break-glass, exceptions) and Conditional Access policies CA001 to CA006, each excluding the break-glass group and each in report-only state until you change it
- Optional pieces that switch on only when their value is set: the security info registration policy CA007 and its trusted location (`trusted_ip_ranges`), the sign-in risk and user risk policies CA008 and CA009 (`enable_risk_policies`, needs P2) and a secretless pipeline identity with a federated credential (`github_repo`)
- `ca_coverage.py`, which checks a policy export against the baseline and prints a coverage matrix with PASS, PARTIAL or GAP per control
- `ca_whatif.py`, which replays sign-in scenarios against the policies, today and when every report-only policy is enforced
- `report_only_review.py`, which gives each report-only policy a READY or NOT READY verdict from real sign-ins
- `privilege_check.py` and `workload_check.py` for privileged roles, admin accounts, app secrets, owners and broad permissions
- A read-only Graph export script and a converter, seven KQL queries, six runbooks, three templates and a one page identity model

## Architecture

[![Access policies and Control baseline feed Measure coverage. Output and review paths show Evidence summary and Uncovered condition.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 17` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Confirm policy interactions with report-only sign-in results.

### Reference design


```mermaid
flowchart TB
    subgraph Personas[Personas, each a group with an owner]
      EMP[Employees]
      CON[Contractors and BYOD]
      GST[Guests]
      ADM[Admin accounts]
      WL[Workloads]
      BG[Break-glass]
    end
    subgraph Policies[Conditional Access, report-only first]
      LEG[CA001 block legacy auth]
      AD[CA002 phishing-resistant MFA]
      MFA[CA003 and CA004 MFA]
      DEV[CA005 limited session, CA006 compliant device]
      REG[CA007 registration from trusted locations]
      RISK[CA008 and CA009 risk, P2]
    end
    subgraph Priv[Privilege and workload]
      PIM[Eligible roles in PIM]
      MI[Managed identity or federated credential]
    end
    EMP --> MFA --> DEV
    CON --> MFA
    CON --> DEV
    GST --> MFA
    ADM --> AD --> PIM
    WL --> MI
    BG -. excluded from all .-> Policies
    LEG --> TENANT[Apps and data]
    DEV --> TENANT
    PIM --> TENANT
    MI --> TENANT
    TENANT --> LOGS[(Sign-in and audit logs)]
    LOGS --> REVIEW[Report-only review, break-glass alert]
```

## Report-only to enforcement flow

Every policy follows the same path. The break-glass check and the rollback are part of the flow, not afterthoughts.

```mermaid
flowchart LR
    A[Create in report-only] --> B[Replay scenarios with ca_whatif.py]
    B --> C[Collect two weeks of sign-ins]
    C --> D{report_only_review.py says READY?}
    D -->|no| E[Fix the cause: enrol device, replace client, register key]
    E --> C
    D -->|yes| F[Fill the change record and name the rollback]
    F --> G[Enforce one policy in a staffed window]
    G --> H{Failures or break-glass alert in the first hour?}
    H -->|yes| I[Roll back with one variable change]
    I --> C
    H -->|no| J[Weekly checks and quarterly break-glass test]
```

## Deploy

Run the checkers on the sample data first. They need only Python 3:

```bash
python3 scripts/ca_coverage.py data/ca-policies.sample.json config/baseline.json --today 2026-11-25
python3 scripts/ca_whatif.py data/ca-policies.sample.json data/scenarios.sample.json
python3 scripts/report_only_review.py data/signins-report-only.sample.json config/baseline.json
python3 scripts/privilege_check.py data/role-assignments.sample.json data/users.sample.json config/baseline.json
python3 scripts/workload_check.py data/service-principals.sample.json config/baseline.json --today 2026-11-25
```

Each one exits 1 because the sample data contains deliberate problems. The `--today` option fixes the clock so the output repeats. The sample policy export, the sample sign-ins and the sample scenarios are separate synthetic sets, so the policy names in the sign-in sample (for example CA010) do not have to match the policy export.

Then check a real tenant. This only reads:

```bash
az login
./scripts/collect-entra-exports.sh ./exports 14
python3 scripts/ca_coverage.py exports/ca-policies.json config/baseline.json
python3 scripts/privilege_check.py exports/role-assignments.json exports/users.json config/baseline.json
python3 scripts/workload_check.py exports/service-principals.json config/baseline.json
python3 scripts/report_only_review.py exports/signins-report-only.json config/baseline.json
```

The export takes the first page of each Graph list (up to 999 rows), reads sign-ins only with Entra ID P1, and takes account types from the user name prefix (`ADMIN_PREFIX`, `BREAKGLASS_PREFIX`). Change `account_type()` in `scripts/normalise_exports.py` if your naming differs.

### Deploy with Terraform

Use a lab tenant or a pilot group. A default apply creates the five groups and six Conditional Access policies, all in report-only state, all excluding the break-glass group. Nothing is enforced and nobody is blocked.

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars   # fill in real values, never commit this file
terraform init
terraform plan -out tfplan
terraform apply tfplan
```

| To switch on | Set | What you need |
|---|---|---|
| Security info registration policy | `trusted_ip_ranges` | Your office or VPN egress ranges in CIDR form |
| Sign-in risk and user risk policies | `enable_risk_policies = true` | Microsoft Entra ID P2 |
| Secretless pipeline identity | `github_repo` | The owner and repository name to trust |
| Enforce one policy | `state_overrides = { CA001 = "enabled" }` | A completed change record |

The identity that runs Terraform needs Microsoft Graph application permissions with admin consent: `Policy.ReadWrite.ConditionalAccess`, `Policy.Read.All`, `Group.ReadWrite.All`, `Application.ReadWrite.All` and `Directory.Read.All`. Add the members to the persona groups yourself or through your HR feed, access packages or dynamic rules, because the stack does not manage membership. Add the two break-glass accounts to the break-glass group before you enforce anything.

Production behaviour is the default wherever it cannot break a lab: every policy excludes the emergency accounts, legacy authentication is covered, admins get the phishing-resistant strength, unmanaged browser sessions are limited rather than blocked, and the risk policies and the registration policy stay off until their licence or ranges exist. The one lab-safe position is the state itself: report-only. It is listed in the design decisions.

Through GitHub Actions: run the `terraform-deploy` workflow with stack `P17_ZT_IDENTITY`. The identity needs the Graph permissions above. The repository CI runs `terraform fmt` and `terraform validate` on this stack on every change. See `docs/terraform-workflow.md` at the repository root.

Privileged Identity Management is a runbook, not Terraform, because role eligibility depends on licences and approvers that differ per tenant. Follow `runbooks/05-privileged-and-workload-identity.md`, or see project 19.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 17: Assess and set the baseline, Design the persona model, Deploy the policies in report-only, Read the report-only results, Remove the standing ways in, Enforce one policy at a time and run it" width="100%"></p>

#### Step 1. Assess and set the baseline

Follow `runbooks/01-assess-and-baseline.md`. Export the read-only data, edit `config/baseline.json` to your own groups, admin roles and limits, then run the three checkers.

```bash
./scripts/collect-entra-exports.sh ./exports 14
python3 scripts/ca_coverage.py exports/ca-policies.json config/baseline.json
python3 scripts/privilege_check.py exports/role-assignments.json exports/users.json config/baseline.json
python3 scripts/workload_check.py exports/service-principals.json config/baseline.json
```

**Done when:** every GAP, PARTIAL and finding has an owner and a date in `templates/persona-register.md`.

#### Step 2. Design the persona model

Follow `runbooks/02-design-the-model.md`. Fill the persona matrix in `docs/zero-trust-model.md`, decide how exceptions are granted and what happens on an unmanaged device, and agree it with the identity and security owners.

**Done when:** each persona has a group with an owner, a membership source and a policy, and the matrix is signed off.

#### Step 3. Deploy the policies in report-only

Copy `terraform.tfvars.example`, then plan and apply in a lab or a pilot tenant. Every policy is created in report-only state and excludes the break-glass group. Replay your own scenarios before any user is affected.

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform plan -out tfplan
terraform apply tfplan
python3 ../scripts/ca_whatif.py ../data/ca-policies.sample.json ../data/scenarios.sample.json
```

**Done when:** the apply succeeds, `terraform output policy_states` shows report-only everywhere, and the replay has no unexplained MISMATCH.

#### Step 4. Read the report-only results

Wait at least two weeks, export the sign-ins and ask each policy for a verdict. Fix the cause of each failure (enrol the device, replace the legacy client, register the FIDO2 key). Never add an exclusion just to turn a verdict green.

```bash
./scripts/collect-entra-exports.sh ./exports 14
python3 scripts/report_only_review.py exports/signins-report-only.json config/baseline.json
```

**Done when:** the first policies you plan to enforce show READY, or each failure has an owner and a date.

#### Step 5. Remove the standing ways in

Follow `runbooks/05-privileged-and-workload-identity.md`. Move admin roles to eligible assignments on dedicated cloud-only accounts, replace app secrets with managed identities or federated credentials, and test the break-glass accounts using `runbooks/04-break-glass.md`.

```bash
python3 scripts/privilege_check.py exports/role-assignments.json exports/users.json config/baseline.json
python3 scripts/workload_check.py exports/service-principals.json config/baseline.json
```

**Done when:** the only permanent privileged assignments are the break-glass accounts, and the break-glass test is recorded.

#### Step 6. Enforce one policy at a time and run it

Follow `runbooks/06-enforce-and-operate.md`. Fill `templates/policy-change-record.md`, set one policy in `state_overrides`, apply, watch the first hour, and keep the rollback to one variable change.

```hcl
state_overrides = { CA001 = "enabled" }
```

**Done when:** every baseline control shows PASS in `ca_coverage.py`, and the weekly review has no unowned finding.

<!-- rollout:end -->

## Verify

Run the five checkers on the sample data. These are the real outputs, with the clock fixed where a date matters.

Policy coverage against the baseline:

```text
CONTROL  WHAT IT PROVES                        STATUS   EVIDENCE
-------  ------------------------------------  -------  --------------------------------------------------------------------------------------------------
ZT-02    Legacy authentication blocked         PASS     CA001 Block legacy authentication
ZT-03    Admins need phishing-resistant MFA    PARTIAL  CA002 Admins require phishing-resistant MFA (report-only)
ZT-04    Employees need MFA on all apps        PASS     CA003 Employees require MFA on all apps
ZT-05    Guests need MFA on all apps           PARTIAL  CA004 Guests require MFA on Office 365 (enforced)
ZT-06    Unmanaged devices limited             PASS     CA005 Require compliant device for Office 365
ZT-07    Sign-in and user risk handled         PARTIAL  sign-in risk: CA006 Sign-in risk medium and above requires MFA (report-only); user risk: no policy
ZT-10    Security info registration protected  GAP      no policy

SEVERITY  CHECK  TARGET                                                          DETAIL
--------  -----  --------------------------------------------------------------  -----------------------------------------------------------------------------------
CRITICAL  ZT-01  CA005 Require compliant device for Office 365                   enforced policy can reach break-glass accounts and does not exclude ZT-BreakGlass
HIGH      ZT-03  CA002 Admins require phishing-resistant MFA                     admin roles not covered: Conditional Access Administrator, SharePoint Administrator
HIGH      ZT-03  CA002 Admins require phishing-resistant MFA                     admin policy is report-only, so admins are not protected yet
MEDIUM    ZT-05  CA004 Guests require MFA on Office 365 (enforced)               guest MFA covers only some apps or is not enforced
MEDIUM    ZT-07  CA006 Sign-in risk medium and above requires MFA (report-only)  sign-in risk policy is missing or not enforced
MEDIUM    ZT-07  tenant                                                          no user risk policy
MEDIUM    ZT-08  CA002 Admins require phishing-resistant MFA                     report-only for 66 days, limit 30
MEDIUM    ZT-09  CA003 Employees require MFA on all apps                         1 named user exclusion(s)
MEDIUM    ZT-10  tenant                                                          security info registration is open from anywhere
LOW       ZT-11  CA007 Register security info from trusted locations only        policy is disabled

10 findings: 1 critical, 2 high, 6 medium, 1 low
```

Scenario replay, today and when report-only policies are enforced:

```text
SCENARIO                                           TODAY                         WHEN REPORT-ONLY IS ENFORCED  CHANGE   EXPECTED  RESULT
-------------------------------------------------  ----------------------------  ----------------------------  -------  --------  --------
Employee, compliant laptop, browser                ALLOW: MFA, compliant device  ALLOW: MFA, compliant device  same     ALLOW     ok
Employee, personal phone, browser                  BLOCK: device not compliant   BLOCK: device not compliant   same     ALLOW     MISMATCH
Contractor, BYOD laptop, browser                   BLOCK: device not compliant   BLOCK: device not compliant   same     ALLOW     MISMATCH
Guest partner, browser, Office 365                 BLOCK: device not compliant   BLOCK: device not compliant   same     ALLOW     MISMATCH
Guest partner, line of business app                ALLOW: no extra control       ALLOW: no extra control       same     ALLOW     ok
Admin with FIDO2 key, managed device               ALLOW: no extra control       ALLOW: FIDO2                  changes  ALLOW     ok
Admin with push MFA only                           ALLOW: no extra control       BLOCK: needs a FIDO2 key      changes  BLOCK     ok
Employee, legacy IMAP client                       BLOCK: CA001 block            BLOCK: CA001 block            same     BLOCK     ok
Break-glass account, unmanaged laptop, Office 365  BLOCK: device not compliant   BLOCK: device not compliant   same     ALLOW     MISMATCH
Employee, medium sign-in risk                      ALLOW: MFA, compliant device  ALLOW: MFA, compliant device  same     ALLOW     ok
Register security info, untrusted location         ALLOW: no extra control       ALLOW: no extra control       same     BLOCK     MISMATCH

11 scenarios, 5 mismatch(es)
  MISMATCH: Employee, personal phone, browser
  MISMATCH: Contractor, BYOD laptop, browser
  MISMATCH: Guest partner, browser, Office 365
  MISMATCH: Break-glass account, unmanaged laptop, Office 365
  MISMATCH: Register security info, untrusted location
```

Report-only review from sign-ins:

```text
POLICY                                            APPLIED  OK   PROMPT  FAIL  RATE   USERS  VERDICT
------------------------------------------------  -------  ---  ------  ----  -----  -----  ---------
CA002 Admins require phishing-resistant MFA       53       45   0       8     15.1%  2      NOT READY
CA006 Sign-in risk medium and above requires MFA  40       0    40      0     0.0%   0      READY
CA010 Require compliant device for Office 365     234      177  0       57    24.4%  18     NOT READY

  CA002 Admins require phishing-resistant MFA: failure rate 15.1% is above 2.0%
  CA002 Admins require phishing-resistant MFA: would fail for admin.priya@contoso.example, admin.sam@contoso.example
  CA002 Admins require phishing-resistant MFA: 8 failure(s), no phishing-resistant method
  CA010 Require compliant device for Office 365: failure rate 24.4% is above 2.0%
  CA010 Require compliant device for Office 365: 48 failure(s), device not compliant
  CA010 Require compliant device for Office 365: 9 failure(s), legacy client

3 policies reviewed, 2 not ready
```

Privileged access and admin accounts:

```text
SEVERITY  CHECK  TARGET                        DETAIL
--------  -----  ----------------------------  ---------------------------------------------------------------------------------
CRITICAL  ZT-13  admin.priya@contoso.example   permanent active Global Administrator
CRITICAL  ZT-13  breakglass03@contoso.example  permanent active Global Administrator
CRITICAL  ZT-13  j.morgan@contoso.example      permanent active Global Administrator
HIGH      ZT-12  Global Administrator          7 principals hold the role, baseline allows 4
HIGH      ZT-13  admin.priya@contoso.example   permanent active Exchange Administrator
HIGH      ZT-13  admin.sam@contoso.example     permanent active Security Administrator
HIGH      ZT-14  j.morgan@contoso.example      holds Global Administrator, Privileged Role Administrator on a day to day account
HIGH      ZT-15  admin.priya@contoso.example   admin account is synchronised from on-premises
MEDIUM    ZT-17  break-glass accounts          3 accounts, baseline expects 2
LOW       ZT-16  admin.priya@contoso.example   admin account has a mailbox

10 findings: 3 critical, 5 high, 1 medium, 1 low
```

Workload identity:

```text
SEVERITY  CHECK  TARGET                 DETAIL
--------  -----  ---------------------  ----------------------------------------------------
HIGH      WI-01  contoso-ci-deployer    client secret on an app with Directory.ReadWrite.All
HIGH      WI-01  contoso-report-export  client secret on an app with Mail.ReadWrite
MEDIUM    WI-02  contoso-ci-deployer    secret is 269 days old, limit 180
MEDIUM    WI-02  contoso-hr-sync        secret is 350 days old, limit 180
MEDIUM    WI-04  contoso-hr-sync        application has no owner
LOW       WI-03  contoso-report-export  secret expired 2026-07-05 and is still on the app
LOW       WI-05  contoso-report-export  no sign-in for 177 days

7 findings: 2 high, 3 medium, 2 low
```

Every row has a reason. CA005 in the sample requires a compliant device for all users on Office 365 and does not exclude the break-glass group, so the break-glass account, the contractor, the guest and the personal phone are all blocked: the coverage check raises ZT-01 as critical and the replay shows four expected-allow scenarios ending in BLOCK. The Terraform stack avoids this by limiting browser sessions on unmanaged devices (CA005) and asking for a compliant device only in native apps (CA006). The admin policy is still in report-only after 66 days and covers four of the six admin roles, so the replay shows that an admin with push MFA only would be blocked on enforcement, and the report-only review names the two admin accounts that would fail. The sign-in risk policy has 40 prompts and no failures, so it is READY. The privilege check finds a day to day account holding Global Administrator, a synchronised admin account with a mailbox, and three break-glass accounts where the baseline plans two.

After a lab deploy, check the result in the tenant:

```bash
terraform output policy_states
az rest --method get --url "https://graph.microsoft.com/v1.0/identity/conditionalAccess/policies?\$select=displayName,state" \
  --query "value[].[displayName,state]" --output table
```

Every policy should show `enabledForReportingButNotEnforced`. Run `ca_coverage.py` on a fresh export. The checks that depend on enforcement (ZT-02 to ZT-06) should read PARTIAL because the policies exist but are not enforced, and no ZT-01 finding should appear. After a few days of sign-ins, `queries/report-only-results.kql` should list each policy with its report-only results.

## Folder contents

| Path | What it is |
|---|---|
| `terraform/` | Terraform stack: persona groups, trusted location, Conditional Access policies CA001 to CA009, optional pipeline identity |
| `config/baseline.json` | The standard the checkers compare against |
| `data/` | Synthetic policy export, scenarios, report-only sign-ins, role assignments, users and service principals |
| `scripts/ca_coverage.py` | Policy coverage matrix and hygiene checks, exit code 1 on any gap or finding |
| `scripts/ca_whatif.py` | Scenario replay, today and at enforcement, exit code 1 on a mismatch |
| `scripts/report_only_review.py` | READY or NOT READY verdict per report-only policy |
| `scripts/privilege_check.py` | Role assignment and admin account checks |
| `scripts/workload_check.py` | App secret, owner and permission checks |
| `scripts/ztlib.py` | Shared helpers |
| `scripts/collect-entra-exports.sh` | Read-only Microsoft Graph export through `az rest` |
| `scripts/normalise_exports.py` | Turns the Graph export into the layout the checkers read |
| `queries/` | KQL for break-glass sign-ins, report-only results and failures, legacy authentication, admin sign-ins, policy changes and guests |
| `runbooks/` | Assess, design, report-only rollout, break-glass, privileged and workload identity, enforce and operate |
| `templates/` | Policy change record, break-glass test record, persona and exception register |
| `docs/zero-trust-model.md` | The model on one page and the control to check map |

## Design decisions

| Decision | Reason |
|---|---|
| Personas first, policies second | A policy set without a persona matrix cannot be explained to an auditor or a new engineer, and it drifts. |
| Everything starts in report-only | Enforcement mistakes lock people out. Two weeks of results show what a policy would hit before it hits anyone. |
| Break-glass group excluded from every policy | One missed policy is a tenant lockout. The Terraform makes the exclusion a default, and ZT-01 checks every policy in the tenant, not only ours. |
| Limited browser session for unmanaged devices | A blanket compliant device rule blocks contractors and guests. A limited session lets them work without receiving a copy. Native apps cannot be limited, so they require a compliant device. |
| Authentication strengths, not a single MFA grant | Admins need phishing-resistant methods, staff need MFA. A strength says which, and the replay tool shows who would be blocked. |
| Exception group with a register, not named user exclusions | A named exclusion has no owner and no expiry. The group is visible, reviewable and checked by ZT-09. |
| Separate cloud-only admin accounts | The day to day account is the one that gets phished. A role on a synchronised or mailbox account carries on-premises and email risk into the cloud. |
| Role eligibility in a runbook, not Terraform | It depends on licences and approvers that differ per tenant, and a wrong setting blocks admin work. |
| Workload secrets replaced, not rotated | A federated credential or managed identity has nothing to leak. Rotation only shortens the exposure. |
| Risk policies behind a flag | They need Entra ID P2. Creating a policy a tenant cannot use is noise. |
| Checkers read exports, not live APIs | They run anywhere, they are testable on sample data and the export is evidence you can keep. |
| Authentication strength IDs as variables | The built-in IDs are well known, but a custom strength has its own ID and should not need a code change. |

## Checklist

- [ ] Persona matrix agreed, each persona has a group, an owner and a membership source
- [ ] Break-glass accounts created, in the break-glass group, with credentials held in two places and tested
- [ ] Break-glass sign-in alert created from `queries/breakglass-signins.kql` and received by more than one person
- [ ] Every policy excludes the break-glass group, `ca_coverage.py` reports no ZT-01
- [ ] All policies created in report-only and reviewed for two weeks
- [ ] Each policy has a READY verdict, or every failure has an owner and a date
- [ ] Legacy clients replaced or covered by an exception with an expiry
- [ ] Admins have dedicated cloud-only accounts and phishing-resistant methods registered
- [ ] Privileged roles are eligible, apart from the break-glass accounts
- [ ] Apps use managed identities or federated credentials, and each has two owners
- [ ] Change record filled and rollback tested for each policy before enforcement
- [ ] Policy changes alert outside a change window
- [ ] Weekly checks scheduled and the exception register reviewed

## Going further

- Add Conditional Access for workload identities (Workload ID Premium) with a location limit for the apps that still hold secrets.
- Use cross-tenant access settings to trust MFA and device claims from partner tenants, so guests are not asked twice.
- Put admin accounts behind Privileged Access Workstations or a compliant device filter for the admin portals.
- Add Temporary Access Pass to the onboarding path for new staff and contractors, and issue passes through an access package.
- Replace group based persona membership with entitlement management and access reviews (see project 20).
- Feed the policy and role exports into the identity posture assessment (see project 25) and the audit evidence pack (see project 37).
