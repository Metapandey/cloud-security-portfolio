# 21. SSO and application integration

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 21: SSO and application integration. SAML and OIDC onboarding, SCIM provisioning, B2B guest governance and an AD FS exit plan, all checked against one sign-in standard" width="100%"></p>

A kit for putting applications behind Microsoft Entra ID sign-in and keeping them that way: SAML and OIDC onboarding, SCIM provisioning, B2B guest governance and a wave plan for moving relying parties off AD FS. It holds a sign-in standard, a renderer and dry-run-first deploy script for Microsoft Graph, four checkers that run on sample data (application audit, AD FS wave planner, SCIM check, guest audit), six KQL queries, six runbooks and three templates.

All names, IDs and data in this folder are placeholders or synthetic. Nothing here comes from a real customer, and the group, owner and tenant IDs in `config/params.example.json` and `config/apps.example.json` are examples that the deploy script refuses to apply. Terraform, Bicep and PowerShell are not used. The four checkers and the renderer were run on the sample data and their real output is in the Verify section, the JSON files were parsed, the Python files passed `py_compile` and the shell scripts passed `bash -n`. The apply path of `apply_build.py` was run against a stub `az` command that records each call and returns made-up IDs, so the order of calls, the captured IDs, the secret handling and the refusals were exercised, but nothing was sent to a tenant. The KQL queries were not run. Microsoft Learn confirms the custom application template ID, the `addTokenSigningCertificate` body (a `CN=` display name and an end date up to three years out) and the `BaseAddress` and `SecretToken` secret keys. Seven things were not checked there and need confirming in your tenant: the `{"value": [...]}` shape of the synchronization secrets body, the `scim` template ID for a custom application, the `loginUrl` property on the service principal, the guest role IDs in the authorization policy, the `inboundTrust` fields of a partner policy, whether your tenant refuses vendor entity IDs as identifier URIs, and the column names in `AADProvisioningLogs`. Test in a lab tenant before anything reaches production users.

## Overview

Every application is a small decision that gets made once and lived with for years. Someone picks SAML because the vendor page says so, a certificate is created with a three year life and the notification email goes to the person who left. A client secret is made for two years because it was easier. A wildcard reply URL is added to get past a test. The application is assigned to everyone because assigning a group was one step too many. Provisioning is set to sync the whole directory, a partner is invited as a guest and can open anything, and the old AD FS farm keeps running for the one application nobody can move. Each of these works on the day it is made. Together they are the sign-in outages and the audit findings.

This project makes the decision once and checks it afterwards. A written standard sets the protocol order (OIDC first, SAML when that is all the vendor offers, legacy sign-in only with an exception), the owner count, the credential limits and the guest rules. A renderer turns an application request into Microsoft Graph calls and stops with a list of errors when the request breaks the standard, so a wildcard redirect or a single owner never reaches the tenant. An audit compares the real inventory with the same standard and ranks each gap, from a SAML certificate that expired three weeks ago to an application nobody has signed in to since February. A SCIM check looks at matching, scope, the `active` mapping and the failure rate of each provisioning job. A guest audit looks at who may invite, what a partner organisation can reach and which applications let guests in without Conditional Access. The AD FS planner sorts every relying party into retire, ready, needs work or blocked, and gives each a wave.

### At a glance

| | |
|---|---|
| **Scenario** | Applications need to sign people in through Entra ID, create and remove their accounts from the directory, and let partner guests in without opening everything, and an AD FS farm has to be emptied without breaking any of the applications that use it. |
| **Use it when** | You onboard SaaS or in-house applications to Entra ID, clean up an application estate that grew without a rule, set up SCIM, put guest access on a named list of partners and applications, or plan an exit from AD FS. |
| **Look elsewhere when** | You design the identity model and Conditional Access policies themselves (projects 17 and 18), control access held by applications and service principals, such as stale secrets and unowned registrations (project 23), run the joiner, mover and leaver cycle and guest sponsors (project 20), cut standing admin roles (project 19), or write a findings report for a tenant you do not own (project 25). |
| **You get** | A sign-in standard in `config/sso-standard.json`, a renderer and dry-run-first deploy script for SAML and OIDC applications, SCIM jobs and partner policies, four Python tools that run on sample data (twelve application checks, a wave planner, eight SCIM checks, eight guest checks), six KQL queries, six runbooks, three templates and a note on gotchas. |
| **Main tools** | Microsoft Entra ID (enterprise applications, app registrations, provisioning, cross-tenant access settings), Microsoft Graph through `az rest`, KQL in Log Analytics and Sentinel, Python 3, Bash |
| **Effort** | A day to run the checks and onboard a test application in a lab. A few days for each production application once the vendor side is ready. An AD FS exit runs for months, one wave at a time, because the slow part is the application owner and not the tenant. |

## Where it is used

- Banking and finance teams that must show an auditor that every application has an owner, an access group and a Conditional Access policy, and that a leaver loses access in the application too
- Healthcare and legal firms that give outside advisers, locums and partner firms access to a few applications and must be able to say which ones
- Education organisations and hospitality or manufacturing groups with an old AD FS farm that serves a handful of business applications
- Managed service providers that onboard the same set of applications for every customer and need one standard to check each tenant against

## My work on this

This folder is a generic rebuild. The real work covered:

- I onboarded applications to Microsoft Entra ID single sign-on with SAML and OIDC
- I set up SCIM provisioning, so accounts in the application follow the directory
- I governed B2B guest access to those applications
- I migrated applications from AD FS to Entra ID

Not in this folder: any customer tenant, application, vendor, certificate, group or user, the claim rules and relying party trusts of a real AD FS farm, partner names and tenant IDs, real provisioning logs, and any figures from the engagements. The applications, partners, dates and counts are examples.

## What it builds

- `config/sso-standard.json`, the standard: protocol order, SAML and OIDC limits, owner count, assignment and Conditional Access rules, SCIM rules, guest rules and the AD FS wave rules with a map from each claim rule type to its Entra ID equivalent
- `app_audit.py`, which compares an application inventory with the standard (checks `AP-01` to `AP-12`)
- `adfs_plan.py`, which reads a relying party export and gives each one a status (READY, WORK, BLOCKED or RETIRE), a wave and a note on where each claim rule goes
- `scim_check.py`, which checks provisioning jobs (`SC-01` to `SC-08`) and prints a log summary for each
- `b2b_audit.py`, which checks guest settings, partner policies and guest access to applications (`GB-01` to `GB-08`)
- `render_apps.py`, `apply_build.py` and `deploy-apps.sh`, which write the Graph bodies for each application, its owners, group assignment, SAML certificate, SCIM job and the tenant guest and partner policies, and create them after a dry run
- Six KQL queries, six runbooks, three templates and `docs/sso-notes.md`

## Architecture

[![Application inventory and SSO standard feed Check registrations. Output and review paths show Integration review and Invalid configuration.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 21` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Validate the actual sign-in and provisioning lifecycle in an isolated tenant.

### Reference design


```mermaid
flowchart LR
    REQ[Application request: protocol, URLs, owners, groups] --> RND[render_apps.py checks the request against the standard]
    STD[sso-standard.json] --> RND
    RND -->|errors| REQ
    RND --> GRAPH[Microsoft Graph: app, enterprise app, owners, group assignment, signing certificate]
    GRAPH --> APP[(Enterprise application in Entra ID)]
    APP --> CA[Conditional Access policy for the application]
    APP --> SCIM[SCIM job: assigned users only, active mapped]
    APP --> GST[Partner policy: named applications only]
    APP --> LOGS[Sign-in, audit and provisioning logs]
    LOGS --> AUD[app_audit.py, scim_check.py, b2b_audit.py and KQL]
    AUD -->|findings go back| REQ
```

## AD FS cutover flow

```mermaid
flowchart TD
    A[Export relying parties and 30 days of sign-ins] --> B{Any sign-in in 90 days?}
    B -->|no| C[RETIRE: ask the owner, switch off, keep the export]
    B -->|yes| D{Protocol and claim rules}
    D -->|WS-Federation| E[BLOCKED: application moves to SAML or OIDC first]
    D -->|rule with no equivalent| F[WORK: load the value into an attribute or drop the claim]
    D -->|attribute claims and mapped rules| G[READY: wave 1 under 50 users, wave 2 above]
    F --> G
    G --> H[Create the Entra ID application and test with pilot users]
    H --> I[Switch the application to the Entra ID metadata]
    I --> J{Sign-in failures in 24 hours?}
    J -->|yes| K[Rollback: point the application back at AD FS]
    K --> H
    J -->|no| L[Keep the AD FS trust two weeks, then disable and remove it]
```

## Use

Run the checkers on the sample data first. They need only Python 3:

```bash
./scripts/run-sample-checks.sh
```

That runs the commands below with a fixed date so the output repeats. The audits exit 1 because the sample data holds deliberate problems, and the renderer exits 2 on the bad request:

```bash
T=2026-12-01
python3 scripts/app_audit.py config/sso-standard.json data/apps.sample.json --today $T
python3 scripts/adfs_plan.py config/sso-standard.json data/adfs-relying-parties.sample.json --today $T
python3 scripts/scim_check.py config/sso-standard.json data/scim-provisioning.sample.json
python3 scripts/b2b_audit.py config/sso-standard.json data/cross-tenant.sample.json --today $T
python3 scripts/render_apps.py config/sso-standard.json data/apps.bad-request.sample.json config/params.example.json --out build-bad
python3 scripts/render_apps.py config/sso-standard.json config/apps.example.json config/params.example.json --out build --today $T
```

The sample tenant is made up and "as found": a payroll application whose SAML certificate expired three weeks ago and signs with SHA-1, a finance application that every user can open and that has no owner, a CRM whose client secret expired and that no Conditional Access policy covers, a wildcard redirect, a SCIM job in quarantine that syncs everyone and cannot disable anyone, partner guests who can reach every application, and an AD FS farm with ten relying parties of which one is unused and two use WS-Federation.

### Deploy to a tenant

Use a lab tenant first.

```bash
az login
cp config/params.example.json params.json     # put your group IDs, partners and mailbox in this copy, never commit it
cp config/apps.example.json apps.json         # your application requests
export SCIM_TOKEN_HR_PORTAL='...'             # one variable for each scim.tokenEnv, never written to a file
python3 scripts/render_apps.py config/sso-standard.json apps.json params.json --out build
./scripts/deploy-apps.sh build                # dry run, calls nothing
./scripts/deploy-apps.sh build --apply        # creates the applications, assignments, SCIM jobs and tenant policies
```

The signed-in identity needs consent for `Application.ReadWrite.All`, `Policy.ReadWrite.Authorization`, `Policy.ReadWrite.CrossTenantAccess` and `Synchronization.ReadWrite.All`, and an administrator role that allows each. Use Global Administrator in a lab and the least privileged roles your tenant allows in production.

Production behaviour is the default wherever it cannot break a lab. A request with no group, with one owner, with an http or wildcard redirect or with no notification mailbox stops the render. With `--lab` the renderer switches user assignment off for an application that has no group, allows `http://localhost` redirects and writes a `LAB` marker into the build, so a lab with one person can try the whole flow. A build made from the example IDs carries an `EXAMPLE_IDS` marker and the apply step refuses it. The apply step also refuses when a SCIM token variable is missing and when an application with the same display name already exists. If a call fails part way, the IDs created so far are printed so they can be removed by hand.

The apply step writes `applied.json` into the build folder after every finished call. If one fails, fix the cause and run the same command again: it continues from there and creates nothing twice. Keep the file until every step is done. It holds object IDs, no secrets.

Two things are left out on purpose. SCIM jobs are created but not started, so you test one user on demand first (runbook 3). Blocking inbound B2B by default is a separate file that is only written with `--block-default-inbound`, and runbook 4 says when it is safe to apply: after every active partner has a policy. Credentials are not created for OIDC applications. Add a certificate or a federated credential, and use a client secret only when nothing else works.

### Plan an AD FS exit

```bash
python3 scripts/adfs_plan.py config/sso-standard.json exports/relying-parties.json --json > plan.json
```

`--json` writes the same rows for a ticket or a spreadsheet. Nothing is sent anywhere.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 21: Define the standard, Audit what exists today, Onboard in a lab, Add provisioning and guest rules, Move relying parties off AD FS, Rotate and review week to week" width="100%"></p>

#### Step 1. Define the standard

Follow `runbooks/01-define-the-standard.md`. Agree the protocol order, the owner count, the secret and certificate limits and the guest rules with the application owners and the security lead.

```bash
python3 -m json.tool config/sso-standard.json > /dev/null
```

**Done when:** every application in scope has two owners, a protocol decision and an access group, and every legacy sign-in has a written exception.

#### Step 2. Audit what exists today

Export the application inventory, the provisioning jobs and the guest settings. Run the three audits and keep the output as the "before" record.

```bash
python3 scripts/app_audit.py config/sso-standard.json exports/apps.json
python3 scripts/scim_check.py config/sso-standard.json exports/scim.json
python3 scripts/b2b_audit.py config/sso-standard.json exports/cross-tenant.json
```

**Done when:** the output is saved and every CRITICAL and HIGH finding has an owner.

#### Step 3. Onboard in a lab

Follow `runbooks/02-onboard-an-application.md`. Put your group IDs in a copy of `config/params.example.json`, render, read the dry run and apply. Test with one user in the group and one outside it.

```bash
python3 scripts/render_apps.py config/sso-standard.json apps.json params.json --out build
./scripts/deploy-apps.sh build
./scripts/deploy-apps.sh build --apply
```

**Done when:** the user in the group signs in, the user outside it is refused, and `app_audit.py` shows nothing for the new application.

#### Step 4. Add provisioning and guest rules

Follow `runbooks/03-scim-provisioning.md` and `runbooks/04-b2b-guest-governance.md`. Test one user on demand before starting the SCIM job. Write the partner policies before blocking the default.

```bash
python3 scripts/scim_check.py config/sso-standard.json exports/scim.json
python3 scripts/b2b_audit.py config/sso-standard.json exports/cross-tenant.json
```

**Done when:** no SC-01 to SC-04 finding, a disabled test user is disabled in the application, and every guest domain with sign-ins has a partner policy.

#### Step 5. Move relying parties off AD FS

Follow `runbooks/05-adfs-migration.md`. Work the plan in wave order and keep the AD FS trust for two weeks after each cutover.

```bash
python3 scripts/adfs_plan.py config/sso-standard.json exports/relying-parties.json
```

**Done when:** no READY row is left, every WORK and BLOCKED row has an owner and a date, and AD FS sign-ins are zero for 30 days.

#### Step 6. Rotate and review week to week

Follow `runbooks/06-rotation-and-weekly-run.md`. Run the audits weekly, rotate SAML certificates at 60 days and record each rotation.

```bash
python3 scripts/app_audit.py config/sso-standard.json exports/apps.json
```

**Done when:** the weekly run takes under an hour and no finding has been open without an owner for more than a month.

<!-- rollout:end -->

## Verify

Run the checkers on the sample data. These are the real outputs, with the clock fixed to 2026-12-01.

The audit of the sample application inventory:

```text
SEVERITY  CHECK  TARGET             DETAIL
--------  -----  -----------------  -------------------------------------------------------------------------------------------
CRITICAL  AP-02  Payroll            SAML signing certificate expired 21 days ago, sign-in is failing
HIGH      AP-01  Finance ERP        user assignment is not required, so every user in the tenant can sign in
HIGH      AP-04  Payroll            SAML signs with SHA-1, standard SHA-256
HIGH      AP-05  Field service app  redirect URI http://field.contoso.example/ is not https
HIGH      AP-05  Help desk          wildcard redirect URI https://*.helpdesk.contoso.example/callback
HIGH      AP-07  CRM                client secret expired 6 days ago
HIGH      AP-08  Finance ERP        0 owner(s), standard 2
HIGH      AP-10  CRM                no Conditional Access policy applies to this application
MEDIUM    AP-01  Team wiki          user assignment is not required, so every user in the tenant can sign in
MEDIUM    AP-02  HR portal          SAML signing certificate expires in 19 days, standard warns at 60
MEDIUM    AP-03  Payroll            no notification email for certificate expiry
MEDIUM    AP-06  Field service app  implicit grant is enabled, use the authorization code flow with PKCE
MEDIUM    AP-07  Expense app        client secret lifetime 730 days, standard 180. Prefer a certificate or federated credential
MEDIUM    AP-07  Reporting portal   client secret expires in 14 days
MEDIUM    AP-08  Payroll            1 owner(s), standard 2
MEDIUM    AP-11  Timesheet          password based sign-in, but the application supports SAML or OIDC
LOW       AP-05  Dev sandbox        localhost redirect URI http://localhost:5000/signin-oidc on a production registration
LOW       AP-09  Team wiki          9 users assigned directly, use a group (limit 5)
LOW       AP-12  Old survey tool    no sign-in for 294 days, standard 90. Candidate for removal
LOW       AP-12  Timesheet          no sign-in for 243 days, standard 90. Candidate for removal

20 finding(s): 1 critical, 7 high, 8 medium, 4 low
```

The AD FS plan:

```text
APP               STATUS   WAVE  USERS  PROTOCOL  NOTE
----------------  -------  ----  -----  --------  -----------------------------------------------------------------------------------------------------------------------------------------------
Expense           READY    1     22     saml      group-to-role: Use app roles, or the groups claim limited to groups assigned to the application
Facilities        READY    1     8      saml      issuance-authorization: Require user assignment and assign a group
Contoso intranet  READY    2     380    saml      attribute claims only
Payroll           READY    2     120    saml      mfa-rule: Conditional Access policy targeting the application; token encryption: upload the application's certificate for SAML token encryption
Partner extranet  READY    2     60     saml      ip-restriction: Conditional Access policy with a named location
Old CRM           WORK     3     30     saml      sql-attribute-store: No direct equivalent. Load the value into a directory or extension attribute first
HR reporting      WORK     3     12     saml      custom-script: Claims mapping policy or a custom claims provider. Check the application really needs the claim
Timesheet         BLOCKED  4     45     ws-fed    WS-Federation is not offered for custom applications in Entra ID, the application must move to SAML or OIDC
Dev wiki          BLOCKED  4     0      ws-fed    WS-Federation is not offered for custom applications in Entra ID, the application must move to SAML or OIDC
Survey 2019       RETIRE   -     0      saml      no sign-in for 262 days, confirm with owner@contoso.example and switch off

5 ready, 2 work, 2 blocked, 1 retire
wave 1: 2 app(s), ready, fewer than 50 active users (pilot)
wave 2: 3 app(s), ready, 50 or more active users
wave 3: 2 app(s), needs claim or rule work
wave 4: 2 app(s), blocked until the application changes
```

The SCIM check:

```text
APP            SCOPE     STATE       SUCCESS  FAILED  FAIL RATE
-------------  --------  ----------  -------  ------  ---------
hr-portal      assigned  Healthy     155      2       1%
crm-scim       all       Quarantine  110      69      39%
learning-scim  assigned  Healthy     78       8       9%

SEVERITY  CHECK  TARGET         DETAIL
--------  -----  -------------  -----------------------------------------------------------------------------------------
HIGH      SC-01  crm-scim       no matching attribute, every cycle can create duplicates
HIGH      SC-02  crm-scim       scope is 'all', standard 'assigned'. Everyone in the directory is sent to the application
HIGH      SC-03  crm-scim       job is in Quarantine: EncounteredEscrowProportionThreshold
HIGH      SC-04  crm-scim       'active' is not mapped, so a disabled user stays enabled in the application
HIGH      SC-05  crm-scim       69 of 179 operations failed (39%), limit 20%
MEDIUM    SC-05  learning-scim  8 of 86 operations failed (9%), warning at 5%
MEDIUM    SC-06  crm-scim       no accidental deletion threshold
MEDIUM    SC-07  crm-scim       secret token is 410 days old, standard 180
LOW       SC-08  crm-scim       externalId is not mapped, matching cannot survive a rename
LOW       SC-08  learning-scim  externalId is not mapped, matching cannot survive a rename

10 finding(s): 5 high, 3 medium, 2 low
```

The guest audit:

```text
SEVERITY  CHECK  TARGET           DETAIL
--------  -----  ---------------  ------------------------------------------------------------------------------------------
HIGH      GB-01  tenant           invites allowed from 'everyone', standard 'adminsAndGuestInviters'
HIGH      GB-03  default policy   inbound B2B is open to every organisation and every application, with no domain allow list
HIGH      GB-05  finance-erp      3 guest(s) and no Conditional Access policy for guests
MEDIUM    GB-02  tenant           guest role is 'limited', standard 'restricted'
MEDIUM    GB-04  Tailspin         partner can reach all applications, name the applications instead
MEDIUM    GB-05  team-wiki        25 guest(s) and no Conditional Access policy for guests
MEDIUM    GB-06  finance-erp      3 guest(s) on a sensitive application with no terms of use
MEDIUM    GB-08  adatum.example   4 guest(s) from a domain with no partner policy
MEDIUM    GB-08  wingtip.example  1 guest(s) from a domain with no partner policy
LOW       GB-07  Litware          no guest sign-in for 303 days, standard 180. Remove the partner policy

10 finding(s): 3 high, 6 medium, 1 low
```

The renderer refusing a request that breaks the standard, and the first lines of the dry run for the example requests:

```text
error: bad-app: needs 2 owners, has 1
error: bad-app: group 'nobody' is not in params.groups
error: bad-app: redirect URI https://*.bad.contoso.example/cb has a wildcard
error: bad-app: redirect URI http://bad.contoso.example/cb is not https
error: bad-saml: SAML identifier must be an https URL or a urn
error: bad-saml: SAML needs at least one reply URL
nothing written
```

```text
rendered 4 application(s) and 2 tenant policy call(s), 38 steps, into build
note: params still hold the example IDs, the build cannot be applied
note: apply needs these environment variables: SCIM_TOKEN_HR_PORTAL
dry run: POST https://graph.microsoft.com/v1.0/applicationTemplates/8adf8e6e-67b2-4cf2-a259-e3dc5476c621/instantiate
dry run: PATCH https://graph.microsoft.com/v1.0/applications/{{hr-portal.applicationId}}
dry run: PATCH https://graph.microsoft.com/v1.0/servicePrincipals/{{hr-portal.servicePrincipalId}}
dry run: POST https://graph.microsoft.com/v1.0/servicePrincipals/{{hr-portal.servicePrincipalId}}/addTokenSigningCertificate
dry run: PATCH https://graph.microsoft.com/v1.0/servicePrincipals/{{hr-portal.servicePrincipalId}}
```

Every row has a reason. The payroll application is the one critical finding: its certificate expired 21 days ago and sign-in is failing, and it also signs with SHA-1 and has one owner and no notification mailbox, which is why nobody was told. The finance application is a HIGH twice over because every user can sign in and nobody owns it. The CRM secret expired six days ago and no Conditional Access policy applies to it, and the CRM SCIM job shows the same neglect from the other side: it is in quarantine, it has no matching attribute, it syncs everyone and `active` is not mapped, so a leaver would keep their account in the application. In the AD FS plan the two WS-Federation applications are BLOCKED until the vendor or the owner changes the protocol, the two applications with a SQL attribute store or a script rule are WORK, and the 2019 survey tool has had no sign-in for 262 days, so it is a RETIRE row and not a migration. In the guest audit, anyone can invite, the default policy is open and one partner can reach every application.

Next, the apply path. It was run against a stub `az` that logs every call and returns made-up IDs, with all-zero IDs replaced and one SCIM token in the environment. With no token set it printed `refusing to apply: environment variable(s) not set: SCIM_TOKEN_HR_PORTAL`, with the example IDs it printed `refusing to apply: the build holds the example IDs`, and with real looking IDs it made four duplicate-name lookups and then 38 calls in order (template instantiate, application patch, service principal patch, signing certificate, activate certificate, owners, group assignments, SCIM job and secrets, then the tenant policies) and stored the token with the quote and backslash in it correctly escaped. That proves the script logic, not the Graph calls, which have not been sent to a tenant.

After a lab deploy, compare the tenant results with the expected output below. These examples use synthetic data.

```bash
az rest --method get --url "https://graph.microsoft.com/v1.0/servicePrincipals?\$filter=displayName eq 'Contoso HR portal'" --query "value[].{name:displayName,sso:preferredSingleSignOnMode,assignmentRequired:appRoleAssignmentRequired}" --output table
az rest --method get --url "https://graph.microsoft.com/v1.0/policies/crossTenantAccessPolicy/partners" --query "value[].tenantId" --output tsv
```

You should see the enterprise application with `saml` as its mode and assignment required true, and one partner tenant ID for each partner in your params. Assign a test user in the group and one outside it. The first signs in, the second gets AADSTS50105.

## Folder contents

| Path | What it is |
|---|---|
| `config/sso-standard.json` | The standard: protocols, credential limits, owners, SCIM rules, guest rules, AD FS wave rules |
| `config/apps.example.json` | Four application requests (two SAML, two OIDC, one with SCIM, one for guests) with placeholder IDs |
| `config/params.example.json` | Group IDs, the notification mailbox and one partner, with placeholder values |
| `data/` | Synthetic application inventory, relying party export, SCIM job export, cross-tenant export and a request that breaks the standard |
| `scripts/app_audit.py` | Inventory checks `AP-01` to `AP-12` |
| `scripts/adfs_plan.py` | Relying party statuses, waves and claim rule notes |
| `scripts/scim_check.py` | Provisioning checks `SC-01` to `SC-08` and a log summary |
| `scripts/b2b_audit.py` | Guest and partner checks `GB-01` to `GB-08` |
| `scripts/render_apps.py` | Request checks, Graph bodies, lab mode and markers |
| `scripts/apply_build.py` | Runs a build in order, captures IDs, fills secrets from the environment, continues where it stopped after a failure |
| `scripts/deploy-apps.sh` | Dry run by default, `--apply` runs `apply_build.py` |
| `scripts/ssolib.py` | Shared helpers |
| `scripts/run-sample-checks.sh` | Runs everything on the sample data |
| `queries/` | KQL for sign-in failures, secret failures, configuration changes, AD FS use, provisioning failures and guest sign-ins |
| `runbooks/` | Standard, onboarding, SCIM, guests, AD FS migration, rotation and the weekly run |
| `templates/` | Application onboarding record, AD FS cutover record and rotation record |
| `docs/sso-notes.md` | Gotchas: identifier URIs, reply URLs, certificates, SCIM matching, quarantine, WS-Federation |

## Design decisions

| Decision | Reason |
|---|---|
| One standard file that the renderer, the audits and the planner all read | A request, the tenant and the audit cannot drift apart without a diff showing it. |
| The renderer refuses a bad request and writes nothing | A wildcard redirect is easier to stop before it exists than to find later. A partial build is worse than none. |
| OIDC first, SAML when the vendor requires it, legacy sign-in only with an exception | OIDC has no signing certificate to rotate. The exception record gives a legacy application an owner and a review date. |
| No credential is created for an OIDC application | The safest secret is the one that was never made. The audit flags a secret over 180 days and prefers a certificate or a federated credential. |
| SAML certificate with an end date from the standard, and a shared notification mailbox | The certificate is the most common cause of a sign-in outage, and a person's mailbox stops working when the person does. |
| User assignment required, with a group and two owners | Without assignment every user can sign in, and an application with one owner has no one to ask when that owner leaves. |
| SCIM job created but not started | The first cycle can create or disable many accounts. One user on demand first, then the job. |
| SCIM scope limited to assigned users, with `active` mapped | Syncing the directory sends everyone to the application, and without `active` a leaver keeps a local account. |
| Partner policies name the applications, and trusting a partner's MFA is off by default | A partner that can reach everything is a second tenant admin boundary to defend. Trusting its MFA is a business decision, not a default. |
| Default inbound block is a separate file, applied last | Blocking the default first locks out every partner that has no policy yet. |
| AD FS trust kept for two weeks after cutover | Rollback is changing the application back. It stops being possible the day the trust is deleted. |
| WS-Federation applications are BLOCKED, not forced | Entra ID does not offer the protocol for custom applications. Pretending otherwise only moves the failure to cutover day. |
| Secrets from the environment, never from files | A token written to a build folder ends up in a ticket, a chat or a commit. |
| Tools read exports, not live APIs | They run anywhere, they are testable on sample data and the export is evidence you can keep. |
| Graph bodies, not Terraform | Applications are created once and changed rarely, and the standard file is the source of truth. Project 17 holds the Terraform baseline for the policies around it. |

## Checklist

- [ ] Every application has two owners, an access group with assignment required and a Conditional Access policy that applies to it (`AP-01`, `AP-08`, `AP-10`)
- [ ] No SAML certificate expires inside 60 days and each one has a shared notification mailbox (`AP-02`, `AP-03`)
- [ ] No redirect URI is http or has a wildcard, and no application uses the implicit grant (`AP-05`, `AP-06`)
- [ ] No client secret is past its expiry or longer than the limit, and certificates or federated credentials replace secrets where possible (`AP-07`)
- [ ] Every legacy sign-in has a recorded exception with a review date (`AP-11`)
- [ ] Each SCIM job syncs assigned users only, has a matching attribute and `active` mapped, and none is in quarantine (`SC-01` to `SC-04`)
- [ ] A disabled test user was disabled in the application within one cycle
- [ ] Guests are limited to a restricted role, invites are limited, and every partner policy names its applications (`GB-01`, `GB-02`, `GB-04`)
- [ ] Every application guests use has Conditional Access for guests, and sensitive ones have terms of use (`GB-05`, `GB-06`)
- [ ] The default inbound block was applied only after every active guest domain had a partner policy (`GB-08`)
- [ ] Every AD FS relying party is RETIRE, READY, WORK or BLOCKED with an owner and a date, and each cutover has a rollback step
- [ ] A person other than the author has read the audit output at least once

## Going further

- Feed the audit output into the identity posture assessment (project 25) and the audit evidence pack (project 37).
- Move the applications that hold service credentials onto managed identities and federated credentials (project 23).
- Add sign-in detections for a reply URL mismatch spike and for an expired secret to Sentinel (project 24). The two queries are the starting point.
- Give guests a sponsor and an end date through access packages (project 20).
- Put the applications behind app-specific Conditional Access policies, with a stronger authentication strength for the sensitive ones (projects 17 and 18).
- Run the three audits on a schedule and open a ticket for each new critical or high finding.
