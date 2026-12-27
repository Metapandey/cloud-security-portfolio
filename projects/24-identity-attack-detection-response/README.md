# 24. Identity attack detection and response

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 24: Identity attack detection and response. KQL detections and playbooks for password spray, suspicious OAuth consent, privilege escalation and account compromise, with analyst approval before any disruptive action" width="100%"></p>

A kit for catching four identity attacks in Microsoft Entra ID and Microsoft 365 and responding without any disruptive step running before an analyst approves it: password spray, suspicious OAuth consent, privilege escalation and account compromise. It holds a detection standard, four KQL detections for Microsoft Sentinel, three triage queries, a Bicep module that deploys the rules and their watchlists from the standard, two Logic App playbooks (one that only comments, one that revokes sessions after an emailed approval), a local detector that runs the same logic on synthetic data, a response planner that enforces the approval gate, a catalogue checker, six runbooks, four templates and a note on gotchas.

All names, IDs and data in this folder are placeholders or synthetic. Nothing here comes from a real customer, and the IP addresses are from the documentation ranges reserved for examples. Terraform is not used. The four Python tools were run on the sample data and their real output is in the Verify section, the JSON files were parsed, the Python files passed `py_compile` and the shell script passed `bash -n`. The checker was also run against a copy where one KQL threshold was changed, and it failed as it should. The Bicep compiles in this repository's GitHub Actions, but it has not been deployed. The KQL was not run against a workspace and the two playbooks were parsed as JSON but not deployed or run, so nothing here has touched a tenant. Six things need confirming in a lab before you trust them: the property names in the consent audit record, the operation names Entra ID writes for permanent, eligible and activated role assignments, the `IdentityInfo` columns for account age and user type, the shape of `Parameters` in `OfficeActivity`, the connector paths in the playbooks, and the Graph permission the revoke playbook needs. Test in a lab workspace before anything reaches production.

## Overview

Most identity breaches do not start with malware. They start with a sign-in that works: a password guessed against fifty accounts, a user who clicks Accept on an app that asks for their mail, an admin role handed out at night, a stolen session that adds a new phone for MFA and a rule that forwards mail to a stranger. Each step leaves a record in the sign-in, audit and mailbox logs, and each record looks ordinary on its own.

This project turns four of those patterns into detections that are specific enough to read in a queue. Password spray looks for one address failing against many users and treats a success from the same address as the serious case. Consent looks for an app that is not on the approved list asking for mail, file or directory scopes, and escalates tenant-wide admin consent. Privilege escalation looks for permanent privileged roles, because the wanted path is eligible assignment and activation through PIM. Account compromise needs two things together, a sign-in from a country the user has not used and a follow-on action such as a new MFA method or a forwarding rule, which keeps travellers out of the queue.

The second half is the response. Every action has a tier. Tier 0 reads or comments and can run on its own. Tier 1 changes something, such as revoking sessions, disabling an account, removing a consent or a role, or blocking an address, and it waits for an approval record with a ticket, an approver who is not the requester and an age under four hours. Privileged accounts need a second approver. Break-glass accounts are refused outright. The response planner applies those rules and prints what is allowed, and it never runs anything itself.

### At a glance

| | |
|---|---|
| **Scenario** | A tenant has sign-in, audit and mailbox logs in Sentinel but no detections for the common identity attacks, or has noisy rules that analysts have learned to ignore. The business wants alerts that mean something and a response that cannot lock out the wrong account. |
| **Use it when** | You need working KQL detections for spray, consent abuse, role grants and mailbox takeover, a way to keep thresholds and queries in step, and a response process with a clear approval step before any disruptive action. |
| **Look elsewhere when** | You want to prevent the sign-in in the first place with risk-based Conditional Access (project 22), cut standing admin roles (project 19), find stale secrets and unowned apps (project 23), run a full hunting and detection engineering programme across endpoint and SaaS logs (project 34), or handle the whole incident through to a client report and a rebuild (projects 38 and 39). |
| **You get** | A standard in `config/detection-standard.json` (`ID-01` to `ID-04`, MITRE mapping, response tiers, approval rules), four detection queries and three triage queries, a Bicep module for rules and watchlists, two playbook templates, a local detector, a response planner, a catalogue checker, six runbooks, four templates and a note on gotchas. |
| **Main tools** | Microsoft Sentinel (scheduled analytics rules, watchlists, Logic Apps playbooks), Microsoft Entra ID logs (`SigninLogs`, `AuditLogs`, `IdentityInfo`), Exchange Online audit (`OfficeActivity`), KQL, Bicep, MITRE ATT&CK, Python 3, Bash |
| **Effort** | An afternoon to run the local checks and read the queries. About a week to deploy the rules disabled, load the watchlists and compare results with a week of real data. Two to four weeks of weekly tuning before the rules are quiet enough to page on. |

## Where it is used

- Banking and finance teams that must show an auditor how account takeover and privilege changes are detected, who approved each containment step and how fast it was done
- Healthcare and legal firms where one taken-over mailbox means client or patient data leaves through a forwarding rule
- Hospitality and manufacturing groups with a small IT team that needs a short list of alerts that matter, with the first checks done automatically
- Education organisations and managed service providers that run many tenants and want one detection standard and one approval rule for all of them

## My work on this

This folder is a generic rebuild. The real work covered:

- I wrote KQL detections for password spray, suspicious OAuth consent, privilege escalation and account compromise
- I wrote playbooks to respond to those detections
- I required analyst approval before any disruptive action

Not in this folder: any customer tenant, workspace, alert, incident, user, application, log record or approval, the real thresholds and tuning history, and any figures from the engagements. The users, apps, addresses and counts are examples.

## What it builds

- `config/detection-standard.json`, the standard: the four detections with MITRE tactics and techniques, schedule, thresholds, entity mappings and response tiers, the privileged and critical role lists, the high risk scopes and the approval rules
- `queries/ID-01-password-spray.kql`, `ID-02-oauth-consent.kql`, `ID-03-privilege-escalation.kql` and `ID-04-account-compromise.kql`, each ending in the columns the rule needs
- `queries/T-01-user-timeline.kql`, `T-02-app-consent-blast-radius.kql` and `T-03-forwarding-rules.kql` for triage
- `infra/identity-detections.bicep`, which builds the four Sentinel scheduled rules and the three watchlists from the standard and the query files
- `playbooks/enrich-incident.logicapp.json` (tier 0, comment only) and `playbooks/revoke-sessions-with-approval.logicapp.json` (tier 1, emailed approval, refuses break-glass accounts)
- `scripts/detect_local.py`, which runs the four detections on flat sample data, and `scripts/respond_plan.py`, which expands alerts into actions and applies the approval gate
- `scripts/check_detections.py`, which fails when a KQL threshold, a runbook, a response tier or the sample alerts drift from the standard
- `watchlists/` with placeholder break-glass accounts, privileged accounts and approved apps
- Six runbooks, four templates and `docs/identity-attack-notes.md`

## Architecture

[![Sign-in samples and Directory events feed Correlate timelines. Output and review paths show Alert summaries and Analyst escalation.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 24` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · The replay uses a fixed clock and cannot measure live ingestion delays.

### Reference design


```mermaid
flowchart LR
    LOGS[SigninLogs, AuditLogs, OfficeActivity, IdentityInfo] --> RULES[Sentinel scheduled rules ID-01 to ID-04]
    WL[Watchlists: break-glass, privileged, approved apps] --> RULES
    STD[detection-standard.json] -->|Bicep builds rules| RULES
    STD -->|check_detections.py| KQL[KQL let values]
    RULES --> INC[Incident with AlertSeverity and Escalate]
    INC --> T0[Tier 0 playbook: comment, no changes]
    INC --> PLAN[respond_plan.py: tiers and approval gate]
    PLAN -->|approved only| T1[Tier 1 action by an analyst]
    PLAN -->|break-glass| MAN[Manual by the incident lead]
    T1 --> CLOSE[Incident record and prevention change]
    CLOSE -->|tuning log| STD
```

## Response flow for one alert

```mermaid
flowchart TD
    A[Alert raised] --> B[Tier 0: enrich and list recent activity]
    B --> C{Break-glass account involved?}
    C -->|yes| M[Refused. Incident lead acts by hand]
    C -->|no| D[Analyst picks a tier 1 action]
    D --> E[Approval record: ticket, approver, time]
    E --> F{Valid?}
    F -->|approver is requester or no ticket| X[Rejected]
    F -->|older than 240 minutes| Y[Expired. Ask again]
    F -->|privileged account and one approver| Z[Waiting for a second approver]
    F -->|yes| G[Command printed. Analyst runs it]
    G --> H[Check the result, note it on the incident]
    H --> I[Close with a prevention change]
```

## Use

Run the checks on the sample data first. They need only Python 3:

```bash
./scripts/run-sample-checks.sh
```

That runs the commands below. The detector exits 1 because the sample data holds deliberate attacks:

```bash
python3 scripts/check_detections.py config/detection-standard.json
python3 scripts/detect_local.py config/detection-standard.json data/signins.sample.json data/events.sample.json --now 2026-12-16T00:00:00Z --json alerts.json
python3 scripts/respond_plan.py config/detection-standard.json alerts.json --now 2026-12-16T10:00:00Z
python3 scripts/respond_plan.py config/detection-standard.json alerts.json --approvals data/approvals.sample.json --now 2026-12-16T10:00:00Z
```

The sample tenant is made up: 59 sign-ins and 15 events covering one spray that succeeded against two accounts (one a break-glass account), three risky consents and two safe ones, two permanent role grants next to a PIM activation and an eligible assignment, and one full mailbox takeover next to a traveller who triggers nothing. It also holds six approval records, each testing one rule of the gate. The detector reads the flat columns the KQL produces after parsing the raw tables, so it tests the logic and not the parsing.

### Deploy the rules

Deploy disabled first, read the queries in the portal and compare them with a week of real data.

```bash
az bicep build --file infra/identity-detections.bicep
az deployment group create --resource-group rg-sentinel \
  --template-file infra/identity-detections.bicep \
  --parameters workspaceName=law-contoso-sentinel enabled=false
```

Production behaviour is the default: the rules are created enabled, create incidents and group repeat alerts for the same account and address for a day. A lab deploy does not break, because `enabled=false` creates them switched off, and `deployWatchlists=false` skips the watchlists if you manage them yourself. The watchlists in `watchlists/` hold placeholders. Replace them before you enable anything, because the queries read them by alias (`BreakGlassAccounts`, `PrivilegedAccounts`, `ApprovedApps`) and a redeploy overwrites what is there.

### Deploy the playbooks

```bash
az deployment group create --resource-group rg-playbooks \
  --template-file playbooks/enrich-incident.logicapp.json
az deployment group create --resource-group rg-playbooks \
  --template-file playbooks/revoke-sessions-with-approval.logicapp.json \
  --parameters ApproverEmail=soc-lead@contoso.com
```

Both use a system-assigned managed identity. Roles, the Graph permission and the Office 365 connection are set up in `runbooks/06-approvals-and-playbooks.md`. The approval playbook is never attached to an automation rule. An analyst runs it from the incident.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 24: Check the catalogue, Fill the watchlists, Deploy the rules in a lab, Turn the rules on and tune, Set up playbooks and approvals, Run the incident runbooks" width="100%"></p>

#### Step 1. Check the catalogue

Read `config/detection-standard.json` and run the checker. It fails if a KQL threshold and the standard disagree.

```bash
python3 scripts/check_detections.py config/detection-standard.json
```

**Done when:** all checks pass and you know which thresholds and watchlists you will change.

#### Step 2. Fill the watchlists

Replace the placeholder rows in `watchlists/` with your own break-glass accounts, privileged accounts and approved apps.

```bash
cat watchlists/break-glass-accounts.csv
```

**Done when:** every break-glass and privileged account is listed and every approved app has an owner.

#### Step 3. Deploy the rules in a lab

Deploy the rules disabled, read the queries in the portal and run them against a week of data.

```bash
az deployment group create --resource-group rg-sentinel --template-file infra/identity-detections.bicep --parameters workspaceName=law-contoso-sentinel enabled=false
```

**Done when:** each query returns without errors and the columns match the entity mappings.

#### Step 4. Turn the rules on and tune

Follow `runbooks/05-tuning-and-weekly-review.md`. Enable the rules, then change one threshold at a time and record it.

```bash
python3 scripts/check_detections.py config/detection-standard.json
```

**Done when:** every incident has a closing reason and no rule is mostly benign.

#### Step 5. Set up playbooks and approvals

Follow `runbooks/06-approvals-and-playbooks.md`. Deploy the enrich playbook, the approval playbook and test a lab incident.

```bash
python3 scripts/respond_plan.py config/detection-standard.json alerts.json --approvals approvals.json --now 2026-12-16T10:00:00Z
```

**Done when:** a lab incident shows approved, rejected and refused outcomes as described.

#### Step 6. Run the incident runbooks

Use runbooks 01 to 04 for real incidents and close each one with `templates/incident-record.md`.

```bash
python3 scripts/detect_local.py config/detection-standard.json data/signins.sample.json data/events.sample.json --now 2026-12-16T00:00:00Z
```

**Done when:** every incident ends with a recorded prevention change.

<!-- rollout:end -->

## Verify

Run the checks on the sample data. These are the real outputs.

The catalogue checker:

```text
CHECK   TARGET          RESULT  DETAIL
------  --------------  ------  -------------------------------------------------------------------
CAT-01  ID-01           PASS    files, tactics, techniques and schedule are valid
CAT-02  ID-01           PASS    4 let value(s) match
CAT-03  ID-01           PASS    rule columns present
CAT-01  ID-02           PASS    files, tactics, techniques and schedule are valid
CAT-02  ID-02           PASS    2 let value(s) match
CAT-03  ID-02           PASS    rule columns present
CAT-01  ID-03           PASS    files, tactics, techniques and schedule are valid
CAT-02  ID-03           PASS    4 let value(s) match
CAT-03  ID-03           PASS    rule columns present
CAT-01  ID-04           PASS    files, tactics, techniques and schedule are valid
CAT-02  ID-04           PASS    5 let value(s) match
CAT-03  ID-04           PASS    rule columns present
CAT-04  approval gate   PASS    tier 0 actions run on their own, every tier 1 action needs approval
CAT-05  triage queries  PASS    2 triage query file(s) exist
CAT-06  sample data     PASS    8 alert(s) match the expected file

TECHNIQUE  DETECTIONS
---------  ----------
T1078.004  ID-04
T1098.003  ID-03
T1110.003  ID-01
T1114.003  ID-04
T1528      ID-02
T1556.006  ID-04

15 passed, 0 failed
```

The detector, with the window ending 2026-12-16 00:00 UTC:

```text
59 sign-in(s) and 15 event(s) read, window ends 2026-12-16 00:00Z
SEVERITY  ESCALATE  ALERT     TIME               ENTITY                                      SUMMARY
--------  --------  --------  -----------------  ------------------------------------------  ---------------------------------------------------------------------------------------------------------------------
High      yes       ID-01-01  2026-12-15 02:10Z  198.51.100.23                               13 users failed, 13 failures, 2 succeeded
High      yes       ID-02-02  2026-12-15 12:05Z  admin.dave@contoso.com -> Data Sync Helper  admin consent, high risk scopes: Directory.ReadWrite.All, Files.ReadWrite.All
High      yes       ID-03-01  2026-12-15 13:00Z  svc.temp@contoso.com                        Global Administrator to svc.temp@contoso.com by admin.dave@contoso.com, permanent (critical role, account 2 days old)
High      yes       ID-04-01  2026-12-15 09:05Z  lena.fischer@contoso.com                    new country VN from 203.0.113.77, then new MFA method (Phone (SMS)), inbox rule forwarding outside
High      no        ID-02-01  2026-12-15 11:45Z  ahmed.khan@contoso.com -> PDF Merge Online  user consent, high risk scopes: Mail.ReadWrite, Mail.Send
High      no        ID-02-03  2026-12-15 16:10Z  sofia.rossi@contoso.com -> Fabrikam Notes   user consent, high risk scopes: Mail.Read
High      no        ID-03-02  2026-12-15 13:20Z  nina.osei@contoso.com                       Exchange Administrator to nina.osei@contoso.com by priv.role.admin@contoso.com, permanent
High      no        ID-04-02  2026-12-15 11:10Z  tariq.aziz@contoso.com                      new country BR from 203.0.113.88, then new MFA method (Authenticator app)
8 alert(s): ID-01 1, ID-02 3, ID-03 2, ID-04 2
```

Eight alerts: one spray, three consents, two role grants and two compromises. What stays quiet is as important. The user with eight failures from one address is not a spray, six users failing once from a shared office address is under the threshold, the approved calendar app and the app that asks only for basic profile scopes raise nothing, the PIM activation, the eligible assignment and the `Reports Reader` grant are ignored, and the traveller with a new country and no follow-on action is not an alert.

The response planner with no approvals prints `17 auto, 2 refused, 24 waiting`, so nothing disruptive is allowed. With the six sample approvals, these rows are the ones that are not automatic or plainly waiting:

```text
ALERT     ACTION                     TARGET                                STATE     REASON
--------  -------------------------  ------------------------------------  --------  -----------------------------------------------------
ID-01-01  require-password-reset     breakglass01@contoso.com              REFUSED   break-glass account, manual only by the incident lead
ID-01-01  revoke-sessions            breakglass01@contoso.com              REFUSED   break-glass account, manual only by the incident lead
ID-01-01  revoke-sessions            priya.shah@contoso.com                APPROVED  by lead.b@contoso.com, ticket INC-0001
ID-03-01  remove-role-assignment     svc.temp@contoso.com                  APPROVED  by lead.b@contoso.com, ticket INC-0002
ID-04-01  revoke-sessions            lena.fischer@contoso.com              REJECTED  approver is the requester
ID-04-01  delete-inbox-rule          lena.fischer@contoso.com              EXPIRED   approved 720 minutes ago, limit is 240
ID-04-02  revoke-sessions            tariq.aziz@contoso.com                WAITING   privileged account, needs a second approver
summary: 2 approved, 17 auto, 1 expired, 2 refused, 1 rejected, 20 waiting
Approved commands (printed, not run):
  [ID-01-01] az rest --method post --url "https://graph.microsoft.com/v1.0/users/priya.shah@contoso.com/revokeSignInSessions"
  [ID-03-01] az rest --method delete --url "https://graph.microsoft.com/v1.0/roleManagement/directory/roleAssignments/<assignment-id>"  # find <assignment-id> for svc.temp@contoso.com with a GET on roleAssignments
Nothing was executed. Tier 1 actions are never run without an APPROVED row.
```

The self-approved revoke is rejected, the approval from the night before is expired, the privileged account with one approver is still waiting, the break-glass account is refused even though a record exists for it, and only the two valid approvals print a command. The `<assignment-id>` in the second command is a lookup the runbook explains.

Checking the checker: changing `let minUsers = 10;` to `5` in a copy of the spray query makes it print `CAT-02  ID-01  FAIL  minUsers: query has '5', standard has '10'`.

On a real workspace, a rule is working when it deploys without a query error, returns rows on a known test case and each incident shows the entities in the mapped columns. After you deploy the rules disabled, run each query by hand over a week of data before you enable it.

## Folder contents

| Path | What it is |
|---|---|
| `config/detection-standard.json` | Detections, thresholds, MITRE mapping, entity mappings, response tiers and approval rules |
| `data/` | Synthetic sign-ins and events, the expected alerts and sample approval records |
| `watchlists/` | Placeholder break-glass accounts, privileged accounts and approved apps |
| `queries/ID-01` to `ID-04` | The four detections, each ending in `AlertSeverity`, `Escalate` and the entity columns |
| `queries/T-01` to `T-03` | User timeline, consent blast radius and forwarding rules for triage |
| `infra/` | Bicep module for the rules and watchlists and an example parameter file |
| `playbooks/` | Tier 0 enrich playbook and tier 1 revoke-with-approval playbook as ARM templates |
| `scripts/detect_local.py` | Runs the four detections on sample data |
| `scripts/respond_plan.py` | Expands alerts into actions and applies the approval gate. Executes nothing |
| `scripts/check_detections.py` | Keeps the standard, the KQL, the runbooks and the sample alerts in step |
| `scripts/idlib.py` | Shared helpers |
| `scripts/run-sample-checks.sh` | Runs everything on the sample data |
| `runbooks/` | Spray, consent, privilege escalation, account compromise, tuning and weekly review, approvals and playbooks |
| `templates/` | Incident record, approval record, detection change record and tuning log |
| `docs/identity-attack-notes.md` | Gotchas: baselines, windows, property names, UEBA and approval age |

## Design decisions

| Decision | Reason |
|---|---|
| One standard file feeds the Bicep, the checker and the local detector | Thresholds written in three places drift. The checker fails when a KQL `let` line and the standard disagree. |
| Account compromise needs a new country and a follow-on action | A new country alone is travel, a VPN or a phone on roaming. Adding a new MFA method or a forwarding rule is what an attacker does next. |
| Privilege escalation alerts on permanent assignment, not on activation | PIM activation and eligible assignment are the wanted path (project 19). Alerting on them trains analysts to ignore the rule. |
| Consent matches approved apps by application ID | Anyone can name an app "Calendar Sync". The ID cannot be copied. |
| Admin consent is escalated | It grants the permission to every user in the tenant, not one. |
| Severity and escalate are separate columns | Sentinel has no level above High. `Escalate` is a custom detail the on-call rota can page on. |
| Tier 0 runs on its own, tier 1 never does | Reading is cheap and fast. Revoking or disabling the wrong account is an outage. The planner enforces the tiers. The sample playbook only waits for one emailed approval, so run the planner first. |
| Approvals expire after 240 minutes and need a ticket and a different approver | An old approval was given for a situation that has changed. A ticket gives an audit trail. Self-approval is not approval. |
| Break-glass accounts are refused, not asked about | Their purpose is to work when everything else is locked. An automatic or rushed action on them removes the way back in. |
| Privileged accounts need a second approver | They are the accounts an attacker most wants, and the ones where a wrong disable hurts most. |
| The 14 day baseline in ID-04 | Sentinel limits a rule to 14 days of lookback. A longer history needs a watchlist or a summary table. |
| Rules are created enabled by default, with a switch to create them off | Production should alert. A lab needs to read the queries first. |
| The planner prints commands and the analyst runs them | The approval step stays a human step, and the planner can be tested without credentials. |

## Checklist

- [ ] The three watchlists hold your own break-glass accounts, privileged accounts and approved apps, and an owner is named for every approved app
- [ ] `SigninLogs`, `AuditLogs`, `IdentityInfo` and `OfficeActivity` are connected, and each query runs without error over a week of data
- [ ] The consent property names and the PIM operation names were checked against your own audit records (`T-02` helps)
- [ ] Each rule was deployed disabled, read and compared with real data before it was enabled
- [ ] `check_detections.py` passes after every change to a threshold, a list or a query
- [ ] The tier 0 playbook has its managed identity role and an automation rule, and the tier 1 playbook is not on any automation rule
- [ ] A lab incident went through approved, rejected and refused outcomes, and a break-glass account got the refusal comment
- [ ] Approval records are stored with each incident, with ticket numbers
- [ ] Every closed incident has a closing reason and a recorded prevention change
- [ ] A person other than the author has read the queries and the tuning log at least once

## Going further

- Add the credential and owner change queries from project 23 as detections for a stolen app secret.
- Feed the rule list and the closing reasons into the identity posture assessment (project 25).
- Move to the wider detection programme in project 34: ATT&CK coverage across endpoint and SaaS, more playbooks and false positive tuning.
- Use project 22 to stop the risky sign-ins that these detections only see afterwards, and project 19 to remove the standing roles that ID-03 flags.
- Add a second spray rule grouped by user agent or network owner, and union `AADNonInteractiveUserSignInLogs` into ID-01.
- Build a Logic App for each other tier 1 action, with the same break-glass refusal and emailed approval.
- Run the incident flow end to end as an exercise, from alert to closure, and time each step.

Related lab [I01 Incident response workflow](../../labs#i01)

Related lab [F06 Spend and identity correlation](../../labs#f06)
