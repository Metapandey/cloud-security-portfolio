# 18. Conditional Access and privileged access

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 18: Conditional Access and privileged access. Report-only rollout in rings, a country block that covers every client app, and admin roles that are eligible, not permanent" width="100%"></p>

A staged rollout kit for Conditional Access and privileged access in a Microsoft Entra ID tenant: five policies built in report-only mode with the emergency accounts excluded, a country block that covers every client app type, contractor and personal device onboarding, privileged roles moved to eligible assignments with access reviews, and a release gate that decides ring by ring when a policy is safe to enforce. It includes Graph policy templates, a renderer and deploy script, six Python checkers that run on synthetic data, KQL queries, six runbooks and three record templates.

All names, IDs and data in this folder are placeholders or synthetic. Nothing here comes from a real customer, and the country codes XA and XB are examples that Graph will reject, so replace them with your own ISO 3166 codes. Terraform and PowerShell are not used. The six Python checkers and the policy renderer were run on the sample data and their real output is in the Verify section, the JSON files were parsed, and the deploy script passed `bash -n` and was run in dry run mode only. The calls to Microsoft Graph through `az rest`, the KQL queries and the PIM and access review steps were not run against a tenant, and the policy evaluator in `calib.py` is a small model, not the real Conditional Access service. Check field names against your own exports and test in a lab tenant before anything is enforced.

## Overview

Most Conditional Access incidents have one of three causes. A policy is enforced without a break-glass exclusion and an admin policy locks out the administrators. A policy is narrower than its author thought, so a country block stops the browser and lets desktop apps, mobile apps and older protocols through. Or a device rule meant for staff is enforced on contractors on personal laptops, who then cannot work and get an exception that is never reviewed. Privileged access has the matching problem: administrators hold roles all day, nobody reviews the list, and a single approver on leave blocks the one person who can fix an outage.

This project handles all of these as one staged change. Every policy is created in report-only mode and excludes the break-glass group. A simulator replays scenarios, including the emergency accounts, an admin with push MFA only, a traveller and a contractor on a personal phone, before anything is enforced. A gate reads report-only results per rollout ring (IT team, pilot users, first staff wave, everyone) and gives GO, HOLD, STOP or WAIT. A diagnosis tool explains why a blocked country was still reachable. Privileged roles move to eligible assignments with approval and review, with a check that every approval role has two approvers.

### At a glance

| | |
|---|---|
| **Scenario** | You have to turn on a country block, admin MFA and contractor rules in a live tenant without locking out administrators, break-glass accounts or contractors, and cut the standing admin access at the same time. |
| **Use it when** | You stage a Conditional Access rollout, tighten admin access, onboard contractors on personal devices, or find that a block policy lets some sign-ins through. |
| **Look elsewhere when** | You need the full identity model across admins, staff, guests and workloads (project 17), a deeper PIM design with role settings for every role (project 19), joiner, mover and leaver flows (project 20), risk-based sign-in policies (project 22), or a findings report for a tenant you do not own (project 25). |
| **You get** | Five Graph policy templates, a policy renderer with rollout rings, a dry-run-first deploy script, six Python checkers that run on sample data, nine KQL queries, six runbooks, three templates and a note on the client app scoping gap. |
| **Main tools** | Microsoft Entra Conditional Access (report-only mode, named locations, authentication strengths, session controls), Privileged Identity Management and access reviews (runbook and checker), Microsoft Graph through `az rest`, KQL in Log Analytics and Sentinel, Python 3, Bash |
| **Effort** | A day to run the checks and deploy to a lab, two weeks of report-only data per policy, then one ring at a time. The PIM conversion is a few days per group of administrators. |

## Where it is used

- Banking and finance teams that must show administrators use phishing-resistant sign-in and that a country restriction holds for every app
- Healthcare and legal firms with contractors and agency staff on personal laptops and phones who need web access without a copy of the data
- Hospitality and education organisations where staff travel, devices are mixed and one lockout stops a whole site
- Managed service providers that stage the same policy set across many customer tenants and need a gate and a rollback for each

## My work on this

This folder is a generic rebuild. The real work covered:

- Staged Conditional Access in report-only mode with break-glass exclusions on every policy, together with PIM eligible assignments and access reviews
- Diagnosed a geofencing failure caused by a client app scoping gap
- Designed contractor and BYOD onboarding
- Enforced the policies without admin lockouts

Not in this folder: any customer tenant, group names, policy names, user lists or exclusions, the licences behind them, real IP ranges, countries and domains, and any figures from the engagements. The rings, thresholds, roles and scenarios are examples.

## What it builds

- Five Conditional Access policy templates in `policies/`: a country block that covers all client app types and all apps (CA-18-01), legacy authentication block (CA-18-02), phishing-resistant MFA for eight admin roles (CA-18-03), a limited browser session for contractors (CA-18-04), and a compliant device or app protection requirement for contractors in desktop and mobile apps (CA-18-05). Each excludes the break-glass group and is created in report-only state
- A named location template for the blocked countries
- `render_policies.py`, which fills in your IDs, limits the all-user policies to a rollout ring, enforces one policy at a time, and refuses to write an enforced policy without a change record, a role or group policy below ring 3, or a policy that lacks the break-glass exclusion
- `deploy-policies.sh`, a dry run by default, that creates or updates the policies through Graph and refuses enforced policies without `CHANGE_RECORD`
- `policy_lint.py`, `geofence_gap.py`, `enforce_sim.py`, `rollout_gate.py`, `pim_check.py` and `contractor_check.py`
- Nine KQL queries, six runbooks, three templates and `docs/geofencing-client-app-gap.md`

## Architecture

[![Policy snapshot and Rollout baseline feed Lint decisions. Output and review paths show Policy checks and Scope exception.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 18` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Test emergency access exclusions with the identity team.

### Reference design


```mermaid
flowchart TB
    subgraph People[Who signs in]
      STAFF[Staff in rings 0 to 3]
      CON[Contractors, personal devices]
      ADM[Admin accounts]
      TRV[Travellers in the exception group]
      BG[Break-glass accounts]
    end
    subgraph Policies[Conditional Access, report-only first]
      GEO[CA-18-01 blocked countries, all client apps]
      LEG[CA-18-02 legacy authentication]
      AMFA[CA-18-03 phishing-resistant MFA]
      CB[CA-18-04 limited browser session]
      CA[CA-18-05 compliant device or app protection]
    end
    subgraph Priv[Privileged access]
      PIM[PIM eligible roles, approval, two approvers]
      REV[Access reviews]
    end
    STAFF --> GEO
    STAFF --> LEG
    CON --> CB
    CON --> CA
    ADM --> AMFA --> PIM --> REV
    TRV -. excluded from CA-18-01 .-> GEO
    BG -. excluded from every policy .-> Policies
    Policies --> APPS[Apps and data]
    PIM --> APPS
    APPS --> LOGS[(Sign-in and audit logs)]
    LOGS --> GATE[rollout_gate.py, geofence_gap.py]
```

## Ring rollout and rollback flow

```mermaid
flowchart LR
    A[Render policies in report-only] --> B[Simulate scenarios, enforce_sim.py]
    B --> C[Collect report-only data per ring]
    C --> D{rollout_gate.py}
    D -->|STOP: break-glass would fail| E[Fix the exclusion first]
    D -->|HOLD: failures or too little data| F[Fix the cause, add a dated exception, wait]
    D -->|GO| G[Change record and staffed window]
    E --> C
    F --> C
    G --> H[Enforce one ring]
    H --> I{First hour: blocked admins or any break-glass sign-in?}
    I -->|yes| J[Render the same ring in report-only and apply]
    J --> C
    I -->|no| K{More rings?}
    K -->|yes| H
    K -->|no| L[Weekly lint and quarterly break-glass test]
```

## Deploy

Run the checkers on the sample data first. They need only Python 3:

```bash
T=2026-11-25
python3 scripts/policy_lint.py data/ca-policies.sample.json config/baseline.json --today $T
python3 scripts/geofence_gap.py data/ca-policies.sample.json data/locations.sample.json data/signins-blocked-countries.sample.json config/baseline.json
python3 scripts/enforce_sim.py data/ca-policies.sample.json data/locations.sample.json data/scenarios.sample.json
python3 scripts/rollout_gate.py data/report-only-results.sample.json config/baseline.json
python3 scripts/pim_check.py data/pim-assignments.sample.json data/pim-role-settings.sample.json data/access-reviews.sample.json config/baseline.json --today $T
python3 scripts/contractor_check.py data/contractors.sample.json config/baseline.json --today $T
```

Each one exits 1 because the sample data holds deliberate problems. `--today` fixes the clock so the output repeats. The sample policy export is a made-up tenant "as found", with a country block scoped to browsers only, an admin policy without the break-glass exclusion and a contractor device rule that blocks personal devices.

Then render the policies and test them against the same scenarios:

```bash
cp config/params.example.json params.json     # put your IDs in this copy, never commit it
python3 scripts/render_policies.py params.json --out build
python3 scripts/enforce_sim.py build data/locations.sample.json data/scenarios.sample.json
python3 scripts/policy_lint.py build config/baseline.json
```

### Deploy to a tenant

Use a lab tenant or a pilot group. A default deployment creates five policies, all in report-only state, all excluding the break-glass group. Nobody is blocked.

```bash
az login
# Create the groups (break-glass, exceptions, contractors, ring 0, ring 1, ring 2) and put the two
# emergency accounts in the break-glass group before anything else.
az ad group create --display-name "ZT-BreakGlass" --mail-nickname zt-breakglass
# Create the named location, then copy its ID into params.json as BLOCKED_COUNTRIES_LOCATION.
az rest --method post --url "https://graph.microsoft.com/v1.0/identity/conditionalAccess/namedLocations" \
  --headers "Content-Type=application/json" --body @policies/named-location-blocked-countries.json

./scripts/deploy-policies.sh build            # dry run, calls nothing
./scripts/deploy-policies.sh build --apply    # creates or updates the report-only policies
```

The signed-in identity needs Microsoft Graph delegated or application permissions `Policy.ReadWrite.ConditionalAccess`, `Policy.Read.All` and `Application.Read.All`. The script does not create groups or manage their members. Add members through your HR feed, access packages or dynamic rules.

Production behaviour is the default wherever it cannot break a lab: every policy excludes the emergency accounts, the country block covers all client app types and all apps, admins get the phishing-resistant strength, and contractors on personal devices get a limited browser session instead of a block. The one lab-safe position is the state itself, report-only, and `render_policies.py` will not write an enforced policy unless you pass `--state enabled --change-record` and exactly one `--policy`.

Privileged Identity Management and access reviews are a runbook, not a script, because role settings, licences and approvers differ per tenant. Follow `runbooks/05-pim-eligible-roles-and-reviews.md`, then check the exports with `pim_check.py`. See project 19 for the full role design.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 18: Stage the policies in report-only, Protect the emergency accounts, Close the country block gap, Onboard contractors and personal devices, Make admin roles eligible, Enforce ring by ring" width="100%"></p>

#### Step 1. Stage the policies in report-only

Follow `runbooks/01-stage-in-report-only.md`. Put your IDs in a copy of `config/params.example.json`, render the policies, replay your scenarios and deploy in report-only mode.

```bash
cp config/params.example.json params.json
python3 scripts/render_policies.py params.json --out build
python3 scripts/enforce_sim.py build data/locations.sample.json data/scenarios.sample.json
./scripts/deploy-policies.sh build --apply
```

**Done when:** every `CA-18-*` policy shows `enabledForReportingButNotEnforced` and `policy_lint.py` shows no `CA-01` finding.

#### Step 2. Protect the emergency accounts

Follow `runbooks/02-break-glass-and-exclusions.md`. Create the accounts and the group, load the sign-in alert from `queries/breakglass-signins.kql` and record the first test in `templates/enforcement-change-record.md`.

```bash
python3 scripts/policy_lint.py exports/ca-policies.json config/baseline.json
```

**Done when:** both accounts signed in within the last quarter and the alert reaches two people.

#### Step 3. Close the country block gap

Follow `runbooks/03-geofencing-and-client-app-scope.md`. Find sign-ins from blocked countries that got through, name the cause and fix the policy scope.

```bash
python3 scripts/geofence_gap.py exports/ca-policies.json exports/locations.json exports/signins.json config/baseline.json
```

**Done when:** `geofence_gap.py` shows no gap in the last 14 days and travellers use the exception group.

#### Step 4. Onboard contractors and personal devices

Follow `runbooks/04-contractor-and-byod-onboarding.md`. Use `templates/contractor-onboarding-record.md` for each contractor and check the list every week.

```bash
python3 scripts/contractor_check.py exports/contractors.json config/baseline.json
```

**Done when:** every contractor has a sponsor, an end date, MFA and group membership.

#### Step 5. Make admin roles eligible

Follow `runbooks/05-pim-eligible-roles-and-reviews.md`. Convert one administrator at a time and activate a role once before you remove the permanent assignment.

```bash
python3 scripts/pim_check.py exports/pim-assignments.json exports/pim-role-settings.json exports/access-reviews.json config/baseline.json
```

**Done when:** `pim_check.py` shows no critical or high finding and the only permanent assignments are the break-glass accounts.

#### Step 6. Enforce ring by ring

Follow `runbooks/06-enforce-without-lockouts.md`. Run the gate, fill the change record, enforce one policy for one ring in a staffed window and watch the first hour. `CA-18-01` and `CA-18-02` go ring by ring. `CA-18-03`, `04` and `05` target admins or contractors, so they are enforced with `--ring 3` once every ring is GO.

```bash
python3 scripts/rollout_gate.py exports/report-only-results.json config/baseline.json
python3 scripts/render_policies.py params.json --policy CA-18-01 --ring 0 --state enabled --change-record CHG-0042 --out build
CHANGE_RECORD=CHG-0042 ./scripts/deploy-policies.sh build --apply
```

**Done when:** every policy is enforced for ring 3 or has a dated exception, and the change record is closed.

<!-- rollout:end -->

## Verify

Run the checkers on the sample data. These are the real outputs, with the clock fixed where a date matters.

Policy lint of the sample tenant:

```text
SEVERITY  CHECK  TARGET                                      DETAIL
--------  -----  ------------------------------------------  -------------------------------------------------------------------------------------------------------------------------------
CRITICAL  CA-01  CA103 Admins require MFA                    does not exclude the break-glass group
HIGH      CA-02  CA101 Block countries                       location block ignores client app types: exchangeActiveSync, mobileAppsAndDesktopClients, other
HIGH      CA-06  CA103 Admins require MFA                    admin roles not covered: Conditional Access Administrator, SharePoint Administrator, User Administrator, Helpdesk Administrator
MEDIUM    CA-04  CA104 Contractors require compliant device  1 named user exclusion(s)
MEDIUM    CA-05  CA104 Contractors require compliant device  report-only for 72 days, limit 45
MEDIUM    CA-05  CA106 Require MFA for all users             report-only for 99 days, limit 45

6 finding(s): 1 critical, 2 high, 3 medium
```

Why sign-ins from blocked countries succeeded:

```text
Blocked countries: XA, XB
Geofence policies: CA101 (enabled, clients: browser), CA105 (enabledForReportingButNotEnforced, clients: all)

21 sign-ins from blocked countries: 6 were stopped, 15 succeeded

SUCCEEDED  USERS  WHY                      POLICY  CLIENT TYPE                  FIX
---------  -----  -----------------------  ------  ---------------------------  -------------------------------------------------------------------
12         3      CLIENT_APP_NOT_IN_SCOPE  CA101   mobileAppsAndDesktopClients  set clientAppTypes to all on the geofence policy
2          1      REPORT_ONLY              CA105   mobileAppsAndDesktopClients  enforce the policy through the rollout rings
1          1      USER_EXCLUDED            CA101   browser                      by design: confirm it is the break-glass account and that it alerts

14 succeeded sign-in(s) are a gap, 1 are by design
```

Scenario replay against the sample tenant, which has the problems above:

```text
SCENARIO                                                        TODAY                            WHEN REPORT-ONLY IS ENFORCED        CHANGE   EXPECTED  RESULT
--------------------------------------------------------------  -------------------------------  ----------------------------------  -------  --------  --------
Employee, home country, browser, MFA                            ALLOW: no extra control          ALLOW: no extra control             same     ALLOW     ok
Employee in a blocked country, browser                          BLOCK: CA101 block               BLOCK: CA101 block                  same     BLOCK     ok
Employee in a blocked country, desktop app                      ALLOW: no extra control          ALLOW: no extra control             same     BLOCK     MISMATCH
Traveller with an approved exception, blocked country, browser  BLOCK: CA101 block               BLOCK: CA101 block                  same     ALLOW     MISMATCH
Employee, legacy IMAP client                                    BLOCK: CA102 block               BLOCK: CA102 block                  same     BLOCK     ok
Admin with a FIDO2 key, managed device                          ALLOW: no extra control          ALLOW: no extra control             same     ALLOW     ok
Admin with push MFA only                                        ALLOW: no extra control          ALLOW: no extra control             same     BLOCK     MISMATCH
Break-glass account, Global Administrator, password only        BLOCK: CA103 needs MFA strength  BLOCK: CA103 needs MFA strength     same     ALLOW     MISMATCH
Contractor, BYOD laptop, browser, MFA                           ALLOW: no extra control          BLOCK: CA104 needs compliantDevice  changes  LIMITED   MISMATCH
Contractor, BYOD phone, Outlook app with app protection         ALLOW: no extra control          BLOCK: CA104 needs compliantDevice  changes  ALLOW     MISMATCH
Contractor, BYOD laptop, desktop app, no app protection         ALLOW: no extra control          BLOCK: CA104 needs compliantDevice  changes  BLOCK     ok

11 scenarios, 6 mismatch(es)
  MISMATCH: Employee in a blocked country, desktop app
  MISMATCH: Traveller with an approved exception, blocked country, browser
  MISMATCH: Admin with push MFA only
  MISMATCH: Break-glass account, Global Administrator, password only
  MISMATCH: Contractor, BYOD laptop, browser, MFA
  MISMATCH: Contractor, BYOD phone, Outlook app with app protection
```

The same scenarios against the rendered CA-18 policies:

```text
CA-18-01 Block sign-ins from blocked countries: enabledForReportingButNotEnforced, ring 3
CA-18-02 Block legacy authentication: enabledForReportingButNotEnforced, ring 3
CA-18-03 Admins require phishing-resistant MFA: enabledForReportingButNotEnforced, ring 3
CA-18-04 Contractors get a limited browser session: enabledForReportingButNotEnforced, ring 3
CA-18-05 Contractors in desktop and mobile apps need a compliant device or app protection: enabledForReportingButNotEnforced, ring 3
5 policies written to /tmp/claude-0/b

SCENARIO                                                        TODAY                    WHEN REPORT-ONLY IS ENFORCED                                 CHANGE   EXPECTED  RESULT
--------------------------------------------------------------  -----------------------  -----------------------------------------------------------  -------  --------  ------
Employee, home country, browser, MFA                            ALLOW: no extra control  ALLOW: no extra control                                      same     ALLOW     ok
Employee in a blocked country, browser                          ALLOW: no extra control  BLOCK: CA-18-01 block                                        changes  BLOCK     ok
Employee in a blocked country, desktop app                      ALLOW: no extra control  BLOCK: CA-18-01 block                                        changes  BLOCK     ok
Traveller with an approved exception, blocked country, browser  ALLOW: no extra control  ALLOW: no extra control                                      same     ALLOW     ok
Employee, legacy IMAP client                                    ALLOW: no extra control  BLOCK: CA-18-02 block                                        changes  BLOCK     ok
Admin with a FIDO2 key, managed device                          ALLOW: no extra control  ALLOW: no extra control                                      same     ALLOW     ok
Admin with push MFA only                                        ALLOW: no extra control  BLOCK: CA-18-03 needs phishing-resistant MFA                 changes  BLOCK     ok
Break-glass account, Global Administrator, password only        ALLOW: no extra control  ALLOW: no extra control                                      same     ALLOW     ok
Contractor, BYOD laptop, browser, MFA                           ALLOW: no extra control  LIMITED: limited browser session                             changes  LIMITED   ok
Contractor, BYOD phone, Outlook app with app protection         ALLOW: no extra control  ALLOW: no extra control                                      same     ALLOW     ok
Contractor, BYOD laptop, desktop app, no app protection         ALLOW: no extra control  BLOCK: CA-18-05 needs compliantDevice, compliantApplication  changes  BLOCK     ok

11 scenarios, 0 mismatch(es)
```

Lint of the rendered set. The only finding is expected: the admin policy is report-only until the gate says GO.

```text
SEVERITY  CHECK  TARGET                                          DETAIL
--------  -----  ----------------------------------------------  ----------------------------------------------------------
HIGH      CA-07  CA-18-03 Admins require phishing-resistant MFA  admin policy is not enforced, admins are not protected yet

1 finding(s): 1 high
```

Rollout gate from report-only results:

```text
POLICY    RING                DAYS  EVALUATED  FAILURES  RATE  USERS  VERDICT
--------  ------------------  ----  ---------  --------  ----  -----  -------
CA-18-01  0 IT team           15    90         0         0.0%  0      GO
CA-18-01  1 Pilot users       15    140        1         0.7%  1      GO
CA-18-01  2 First staff wave  8     150        0         0.0%  0      HOLD
CA-18-01  3 Everyone          15    520        16        3.1%  6      HOLD
CA-18-02  0 IT team           15    90         2         2.2%  1      HOLD
CA-18-02  1 Pilot users       15    140        0         0.0%  0      WAIT
CA-18-02  2 First staff wave  15    150        0         0.0%  0      WAIT
CA-18-02  3 Everyone          15    520        0         0.0%  0      WAIT
CA-18-03  3 Everyone          15    60         4         6.7%  4      STOP
CA-18-04  3 Everyone          15    70         1         1.4%  1      GO
CA-18-05  3 Everyone          15    55         5         9.1%  5      HOLD

CA-18-01 ring 2: only 8 days of data, need 14
CA-18-01 ring 3: failure rate 3.1% is above 2.0%
    cause: contractor on a client site (lee.contractor@contoso.example)
    cause: travels for work, no exception (traveller1@contoso.example, traveller2@contoso.example, traveller3@contoso.example)
CA-18-02 ring 0: failure rate 2.2% is above 2.0%
    cause: scanner uses SMTP basic auth (svc.scan2mail@contoso.example)
CA-18-03 ring 3: break-glass account would fail
    cause: break-glass is not excluded and has no FIDO2 key (breakglass01@contoso.example)
    cause: no FIDO2 key registered (admin.kim@contoso.example)
    cause: push MFA only, no FIDO2 key (admin.priya@contoso.example, admin.sam@contoso.example)
CA-18-05 ring 3: failure rate 9.1% is above 2.0%
    cause: BYOD desktop app, no app protection (byod1@contoso.example, byod2@contoso.example, byod3@contoso.example)

11 policy and ring pairs, 5 STOP or HOLD
```

Privileged access and access reviews:

```text
SEVERITY  CHECK   TARGET                            DETAIL
--------  ------  --------------------------------  ---------------------------------------------------------------------------------------
CRITICAL  PIM-01  admin.sam@contoso.example         permanent active Global Administrator
HIGH      PIM-02  admin.lee@contoso.example         permanent active SharePoint Administrator
HIGH      PIM-07  Exchange Administrator            no access review
HIGH      PIM-07  Helpdesk Administrator            no access review
HIGH      PIM-07  SharePoint Administrator          no access review
HIGH      PIM-07  User Administrator                no access review
HIGH      PIM-10  j.morgan@contoso.example          holds Privileged Role Administrator on an account that is not a dedicated admin account
MEDIUM    PIM-03  j.morgan@contoso.example          eligible Privileged Role Administrator has no end date
MEDIUM    PIM-05  Exchange Administrator            activation window 12h, limit 8h
MEDIUM    PIM-05  Privileged Role Administrator     activation window 8h, limit 4h
MEDIUM    PIM-06  Exchange Administrator            activation does not require justification
MEDIUM    PIM-06  SharePoint Administrator          activation does not require MFA
MEDIUM    PIM-08  Privileged Role Administrator     last review 207 days ago, frequency 90
MEDIUM    PIM-09  Privileged Role Administrator     approval needed, 1 approver(s), minimum 2
LOW       PIM-11  Conditional Access Administrator  one reviewer only
LOW       PIM-11  Privileged Role Administrator     one reviewer only
LOW       PIM-11  Security Administrator            one reviewer only

17 finding(s): 1 critical, 6 high, 7 medium, 3 low
```

Contractor accounts:

```text
SEVERITY  CHECK  TARGET                          DETAIL
--------  -----  ------------------------------  --------------------------------------------------------------
CRITICAL  CT-03  old.vendor@contoso.example      ended 2026-08-31 and the account is still enabled
HIGH      CT-01  agency.dev@contoso.example      no sponsor
HIGH      CT-02  agency.dev@contoso.example      no end date
HIGH      CT-05  agency.dev@contoso.example      not in the contractors group, contractor policies do not apply
MEDIUM    CT-06  sub.contractor@contoso.example  no MFA method registered
MEDIUM    CT-07  agency.dev@contoso.example      personal device without app protection: browser only
MEDIUM    CT-07  byod1@contoso.example           personal device without app protection: browser only
LOW       CT-04  long.term@contoso.example       engagement longer than 180 days
LOW       CT-04  old.vendor@contoso.example      engagement longer than 180 days
LOW       CT-04  sub.contractor@contoso.example  engagement longer than 180 days
LOW       CT-08  old.vendor@contoso.example      no sign-in since 2026-09-01
LOW       CT-08  quiet.audit@contoso.example     no sign-in since 2026-08-30

12 finding(s): 1 critical, 3 high, 3 medium, 5 low
```

Deploy script in dry run mode:

```text
dry run: would create or update 'CA-18-01 Block sign-ins from blocked countries' (enabledForReportingButNotEnforced)
dry run: would create or update 'CA-18-02 Block legacy authentication' (enabledForReportingButNotEnforced)
dry run: would create or update 'CA-18-03 Admins require phishing-resistant MFA' (enabledForReportingButNotEnforced)
dry run: would create or update 'CA-18-04 Contractors get a limited browser session' (enabledForReportingButNotEnforced)
dry run: would create or update 'CA-18-05 Contractors in desktop and mobile apps need a compliant device or app protection' (enabledForReportingButNotEnforced)
```

Every row has a reason. The sample country block is scoped to browsers, so 12 sign-ins from desktop and mobile apps got through and the replay shows the desktop scenario allowed. The admin policy has no break-glass exclusion, so the emergency account would be blocked on enforcement, and its MFA strength lets an admin with push MFA through, which the phishing-resistant policy does not. The contractor rule demands a compliant device for everything, so a contractor on a personal laptop is blocked, while the rendered set gives that contractor a limited browser session. The gate holds the country block at ring 2 for too little data and at ring 3 for travellers without an exception, holds legacy authentication at ring 0 for a scanner that still uses basic SMTP, and stops the admin policy because a break-glass account would fail. The PIM check finds a permanent Global Administrator, roles with no access review, a single approver and an eight hour window on a tier 0 role. The contractor check finds an ended contract on an enabled account and an account with no sponsor, no end date and no group.

After a lab deploy, check the result in the tenant:

```bash
az rest --method get --url "https://graph.microsoft.com/v1.0/identity/conditionalAccess/policies?\$select=displayName,state" \
  --query "value[?starts_with(displayName,'CA-18-')].[displayName,state]" --output table
```

Every policy should show `enabledForReportingButNotEnforced`. After a few days of sign-ins, `queries/report-only-daily-by-ring.kql` should list sign-ins evaluated per policy and ring.

## Folder contents

| Path | What it is |
|---|---|
| `policies/` | Five Graph policy templates (CA-18-01 to CA-18-05) and the blocked countries named location |
| `config/baseline.json` | Groups, rings, admin roles, gate limits, PIM limits and contractor limits |
| `config/params.example.json` | The IDs the templates need, with placeholder values |
| `data/` | Synthetic policy export, locations, scenarios, sign-ins, report-only results, PIM exports and contractors |
| `scripts/render_policies.py` | Fills the templates, applies a ring, checks the break-glass exclusion |
| `scripts/deploy-policies.sh` | Dry run by default, creates or updates policies through `az rest` |
| `scripts/policy_lint.py` | Break-glass, client app scope, named exclusion, stale report-only and admin role checks |
| `scripts/geofence_gap.py` | Explains why sign-ins from blocked countries succeeded |
| `scripts/enforce_sim.py` | Scenario replay, today and when report-only policies are enforced |
| `scripts/rollout_gate.py` | GO, HOLD, STOP or WAIT per policy and ring |
| `scripts/pim_check.py` | Role assignment, activation setting and access review checks |
| `scripts/contractor_check.py` | Contractor onboarding and offboarding checks |
| `scripts/calib.py` | Shared helpers and the small policy evaluator |
| `queries/` | KQL for break-glass sign-ins, the geofence gap, report-only data by ring, policy changes, PIM activations, admin lockout signals and contractor sign-ins |
| `runbooks/` | Stage in report-only, break-glass, geofencing, contractors and BYOD, PIM and reviews, enforce without lockouts |
| `templates/` | Enforcement change record, contractor onboarding record, access review record |
| `docs/geofencing-client-app-gap.md` | The scoping gap, how to find it and the design rule |

## Design decisions

| Decision | Reason |
|---|---|
| Report-only first, in rings | A policy that is right for the IT team can still break a contractor. Two weeks per ring show it before it hits anyone. |
| Break-glass group excluded from every policy, checked by lint | One missed policy locks everyone out. The renderer refuses a policy without the exclusion, and lint checks policies written by others. |
| Block policies scoped wide, grant policies scoped narrow | A narrow block policy gives false comfort. A country block that ignores client app types leaks through every app that is not a browser. |
| Exception group, not named users | A named exclusion has no owner or expiry. A group is visible, reviewable and checked by lint. |
| Limited browser session for contractors on personal devices | A compliant device rule blocks them. A limited session lets them work without receiving a copy. Native apps cannot be limited, so they need app protection or a compliant device. |
| Gate reads business need, not raw failure counts | A block policy is meant to fail for unwanted sign-ins. Only users with a reason to sign in count against the policy. |
| Break-glass failure is STOP, not HOLD | It is the one failure that has no workaround once the policy is enforced. |
| Roles become eligible one administrator at a time | Each conversion is tested by an activation before the permanent assignment is removed, so no one loses the only path to a role. |
| Two approvers on every approval role | One approver on leave blocks the person who has to fix an outage. |
| Checkers read exports, not live APIs | They run anywhere, they are testable on sample data and the export is evidence you can keep. |
| Graph templates and a script, not Terraform | Policies change state many times during a rollout, and a ring change is a re-render. Project 17 has the Terraform version of the baseline. |

## Checklist

- [ ] Break-glass accounts created, in the break-glass group, tested and alerting to two people
- [ ] Every policy in the tenant excludes the break-glass group, `policy_lint.py` shows no CA-01
- [ ] Policies created in report-only and the scenario replay has no mismatch
- [ ] Ring groups and the `rollout-rings` watchlist loaded
- [ ] Country block covers all client app types and all apps, `geofence_gap.py` shows no gap
- [ ] Travellers handled through the exception group with an owner and an expiry
- [ ] Contractors have a sponsor, an end date, MFA and group membership, `contractor_check.py` is clean
- [ ] Personal device access agreed: limited browser session, and app protection for apps
- [ ] Administrators have dedicated cloud-only accounts and a phishing-resistant method registered
- [ ] Privileged roles are eligible apart from break-glass, every approval role has two approvers
- [ ] Access reviews run for every privileged role and are inside their frequency
- [ ] Change record filled and rollback tested for each ring before enforcement
- [ ] Policy changes and break-glass sign-ins alert outside a change window

## Going further

- Add the sign-in risk and user risk policies in report-only mode (see project 22).
- Add an authentication context to PIM activation for the tier 0 roles, so the activation itself needs a stronger method.
- Use cross-tenant access settings to trust partner MFA and device claims for guests (see project 20).
- Feed the policy and PIM exports into the identity posture assessment (see project 25) and the audit evidence pack (see project 37).
- Turn `policy_lint.py` and `geofence_gap.py` into a scheduled check that opens a ticket on any new critical or high finding.
- Move the baseline into Terraform with project 17 when the policy set has stopped changing every week.
