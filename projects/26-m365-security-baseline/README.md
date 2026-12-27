# 26. Microsoft 365 security baseline

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 26: Microsoft 365 security baseline. One baseline for Exchange Online, SharePoint, Teams, external collaboration, secure defaults and audit logging, with a checker, staged rollout and an exception register that expires" width="100%"></p>

A kit for setting one security baseline across Exchange Online, SharePoint, OneDrive, Teams, external collaboration, secure defaults and audit logging in a Microsoft 365 tenant, and for keeping it that way. It holds a baseline standard of 34 controls, a read-only collector, a checker that scores an export and applies an exception register, a script that previews or applies the settings that are safe to automate, a drift comparer, six KQL queries, five runbooks, four templates and a note on gotchas. Exceptions are records with an owner, a compensating control and an end date, and they stop protecting a control the day they expire.

All names, IDs and data in this folder are placeholders or synthetic. Nothing here comes from a real customer, and the tenant is a made-up `contoso.example` with an all-zero tenant ID. Terraform and Bicep are not used, because these settings are Microsoft 365 tenant settings and not Azure resources. The Python tools were run on the sample data and their real output is in the Verify section, the JSON files were parsed, the Python files passed `py_compile` and the shell script passed `bash -n`. The checker was also run against modified copies, and it failed as it should. The PowerShell scripts are parsed and linted in this repository's GitHub Actions, but have not been run against a live tenant. They follow the module documentation, so expect to fix property names in a lab. The KQL was not run against a workspace. Check these in a lab before you trust them: the Teams federation allow list property, the Teams cloud storage properties, the `Get-SPOTenant` value for unmanaged devices, the `OfficeActivity` operation names and the audit alert policy names. Test in a lab tenant before you run anything against a customer.

## Overview

A new Microsoft 365 tenant is open by default in many small ways. Mail can be forwarded to any address. Anyone links can be created in a click. Teams accepts chat from any domain. Guests can be invited by every member. Audit logging may be off or short. Each setting has a reasonable argument for being left alone, which is why they are left alone, and why a year later nobody can say what the tenant allows.

A baseline turns those settings into one short list that has a single right answer for each item, an owner, a reason and a fix. This project gives the list a fixed shape. The standard holds 34 controls in six areas: Exchange Online, SharePoint and OneDrive, Microsoft Teams, external collaboration, secure defaults and consent, and audit and logging. Each control names the setting, the rule, the framework references (ISO 27001 Annex A, SOC 2 and HIPAA), the fix command, whether it can be scripted and whether it is safe to apply at once or needs a staged rollout.

The checker reads one settings export and gives each control PASS, FAIL, EXCEPTION or NOT CHECKED. A control with no data is NOT CHECKED and left out of the score, so a collection gap never looks like a pass. The exception register is where the business argues for a setting it needs. A record is valid only when it has an owner, an approver, a compensating control and an end date within 180 days, and Critical controls cannot have one. When the end date passes, the control goes back to FAIL on its own. When a control passes and an exception still exists, the checker calls the exception stale.

The same files serve two readers. A security lead or an auditor gets a score by area, a list of what is open and the register of why. An engineer gets the command for each fix, the query that shows who would be affected, and a month-to-month comparison that shows which setting moved.

### At a glance

| | |
|---|---|
| **Scenario** | A tenant has been running for years on its original settings. Forwarding, sharing, Teams external access, guest invitations and audit logging were never decided, only inherited. An auditor, an insurer or a new CISO asks what the tenant allows, and the answer is a long walk through five admin centres. |
| **Use it when** | You need one agreed set of Microsoft 365 settings, a way to measure the tenant against it, a safe order to turn settings on, and a record of every deliberate exception. |
| **Look elsewhere when** | You want to score identity settings such as Conditional Access, MFA and PIM (project 25). You want sensitivity labels and encryption (project 27). You want DLP, retention and oversharing clean-up (projects 28 and 29). You want device and endpoint settings (project 32). You want live detections on these settings (projects 24 and 34), or a full audit evidence pack (project 37). |
| **You get** | `config/baseline-standard.json` with 34 controls, a read-only collector, a checker with an exception register, a preview-first apply script, a drift comparer, a synthetic tenant export with a previous one and a register, six KQL queries, five runbooks, four templates and a note on gotchas. |
| **Main tools** | Exchange Online, SharePoint Online and Teams PowerShell, Microsoft Graph, KQL for Log Analytics and Sentinel, Python 3 (standard library only), Bash |
| **Effort** | An hour to run the sample checks and read the standard. A day to collect and score a lab tenant. Two to four weeks to roll out the safe and staged controls for a mid-size tenant, most of it spent on user notice and the pilot ring rather than on commands. After that, an hour a month for the drift review. |

## Where it is used

- Banking, finance and legal teams that need to show an auditor how mail forwarding, external sharing and guest access are controlled, and who approved each exception
- Healthcare organisations that must keep audit logging on and keep patient information from leaving through mail rules, Anyone links or personal storage in Teams
- Hospitality, manufacturing and education organisations that share with many partners and suppliers and need to say which domains and which devices are allowed
- Managed service providers that want one baseline for every customer tenant, with exceptions recorded per customer and a monthly comparison that shows drift

## My work on this

This folder is a generic rebuild. The real work covered:

- I set a security baseline for Exchange Online, SharePoint, Teams and external collaboration on two engagements
- I applied secure defaults and set the boundaries for guest access and external sharing
- I turned on audit logging
- I kept an exception register for settings that the business needed to keep

Not in this folder: any customer tenant, setting, mailbox, domain, site, user, export, exception record or report, and any screenshots. The control list, thresholds, severities and exception rules here are a generic reconstruction, and every name and number in the sample data is an example.

## What it builds

- `config/baseline-standard.json`, the standard: 34 controls with the setting path, rule, reason, ISO 27001 / SOC 2 / HIPAA references, fix command, scripted or manual, rollout type, owner, effort and the project that explains more, plus severity weights, rating bands and the exception policy
- `scripts/export-settings.ps1`, a read-only collector for Exchange Online, SharePoint, Teams, Microsoft Graph and Security & Compliance PowerShell that writes the export (not run)
- `scripts/check_baseline.py`, which scores an export, applies the exception register and writes a text table, JSON and a Markdown report
- `scripts/apply-baseline.ps1`, which prints the command for each scripted control and runs it only with `-Apply`, after saving the old value to an undo file (run against stand-in commands only, not a tenant)
- `scripts/compare_exports.py`, which compares two exports and lists regressed, improved and changed controls
- `scripts/validate_baseline.py`, which fails when the standard, collector, apply script, queries, sample data and README disagree
- `scripts/make_sample_data.py`, which regenerates the synthetic export, the previous export and the exception register
- `data/`, a made-up tenant with deliberate weaknesses, the same tenant four weeks earlier, a four-row exception register and the statuses the checker must give
- `queries/Q-01` to `Q-06`, KQL for forwarding rules, external sharing, admin setting changes, guest invitations, audit gaps and legacy protocol use
- Five runbooks, four templates and `docs/baseline-notes.md`

## Architecture

[![Settings snapshot and Exception register feed Compare controls. Output and review paths show Baseline score and Failed setting.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 26` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Confirm collection completeness before interpreting the score.

### Reference design


```mermaid
flowchart LR
    TEN[Microsoft 365 tenant, read access] -->|export-settings.ps1| EXP[m365-settings.json]
    STD[baseline-standard.json] --> CHK[check_baseline.py]
    EXP --> CHK
    REG[exception-register.csv] --> CHK
    CHK --> REP[Score by area, open findings, register health]
    REP --> FIX[apply-baseline.ps1: preview, then -Apply by ring]
    FIX --> TEN
    LOGS[OfficeActivity, SigninLogs, AuditLogs] -->|Q-01 to Q-06| REP
    EXP -->|month to month| CMP[compare_exports.py]
    CMP --> DRIFT[Regressed settings, who changed them]
    STD -->|validate_baseline.py| OK[Standard, collector, queries and samples agree]
```

## Exception flow for one control

```mermaid
flowchart TD
    A[Control fails] --> B{Can it be fixed in the next ring?}
    B -->|yes| C[Fix by ring, collect again]
    B -->|no, the business needs it| D[Request: scope, reason, compensating control, owner, end date]
    D --> E{Valid? 180 days or less, owner, approver, not Critical}
    E -->|no| F[Control stays FAIL, request returned]
    E -->|yes| G[Status becomes EXCEPTION, still counted as open risk]
    G --> H{End date reached?}
    H -->|no| I[Warning 30 days before the end date]
    H -->|yes| J[Control returns to FAIL by itself]
    J --> B
    C --> K{Exception still in the register?}
    K -->|yes| L[Reported as stale, remove it]
```

## Use

Run the checks on the sample data first. They need only Python 3:

```bash
./scripts/run-sample-checks.sh
```

That runs the commands below:

```bash
python3 scripts/validate_baseline.py config/baseline-standard.json
python3 scripts/check_baseline.py config/baseline-standard.json data/m365-settings.sample.json --exceptions data/exception-register.sample.csv --as-of 2026-12-14
python3 scripts/compare_exports.py config/baseline-standard.json data/m365-settings.previous.sample.json data/m365-settings.sample.json
```

The sample tenant is made up: three domains, 250 mailboxes, a SharePoint and OneDrive tenant that allows new and existing guests, a Teams tenant that accepts chat from every known domain, and an audit log that is on but has two mailboxes that bypass it. It gives a mix of results: passes for modern authentication, tenant sharing level and the audit log, failures for forwarding, DMARC, domain allow list and lobby settings, one active exception, one expired exception, one invalid exception and one stale exception.

### Run it on a lab tenant

The collector only reads. Run it in a lab tenant first, compare its output with the sample file and fix any property name that differs.

```powershell
./scripts/export-settings.ps1 -TenantName contoso -AuditRetentionDays 180 -SignInLogsToWorkspace -OutFile m365-settings.json
python3 scripts/check_baseline.py config/baseline-standard.json m365-settings.json --markdown report.md
```

Production values are the default, and nothing is written until you ask. The apply script prints the command for each control and changes the tenant only with `-Apply`, so a lab run cannot break anything by accident. Settings that need a decision (partner domains, DNS records, recipient scope, reviewers) are manual, and the script skips SPO-04 until you pass `-PartnerDomains`. Pass `-AuditRetentionDays` and `-SignInLogsToWorkspace` to the collector only if you have confirmed them, otherwise AUD-04 and AUD-05 are NOT CHECKED. The export holds real domain and mailbox names when run on a real tenant. Keep it out of repositories.

```powershell
./scripts/apply-baseline.ps1 -TenantName contoso -Controls EXO-03,SPO-02,SPO-05,AUD-01          # preview
./scripts/apply-baseline.ps1 -TenantName contoso -Controls EXO-03,SPO-02,SPO-05,AUD-01 -Apply   # change
```

### Run the evidence queries

Run each file in `queries/` in the Log Analytics workspace that holds the tenant's audit and sign-in logs, and save the output with the date. Run `queries/Q-06-legacy-protocol-use.kql` and `queries/Q-01-forwarding-rules.kql` before turning off SMTP AUTH, POP, IMAP or forwarding, because they show who will notice.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 26: Agree the baseline, Collect and check, Apply the safe settings, Stage the risky settings, Record exceptions, Review drift monthly" width="100%"></p>

#### Step 1. Agree the baseline

Read `config/baseline-standard.json` with the owners of messaging, collaboration, identity and security, and follow `runbooks/01-agree-the-baseline.md`. Name an exception approver and a pilot group.

```bash
python3 scripts/validate_baseline.py config/baseline-standard.json
```

**Done when:** owners, the approver and the pilot ring are named and the standard is signed off.

#### Step 2. Collect and check

Run the read-only collector in a lab, then check the export. Follow `runbooks/02-collect-and-check.md`.

```powershell
./scripts/export-settings.ps1 -TenantName contoso -AuditRetentionDays 180 -SignInLogsToWorkspace -OutFile m365-settings.json
```

```bash
python3 scripts/check_baseline.py config/baseline-standard.json m365-settings.json --exceptions exception-register.csv --markdown report.md
```

**Done when:** every FAIL has been confirmed in the admin centre.

#### Step 3. Apply the safe settings

Preview, then apply the controls marked safe in one change. Follow `runbooks/03-roll-out-by-ring.md`.

```powershell
./scripts/apply-baseline.ps1 -TenantName contoso -Controls EXO-03,SPO-02,SPO-05,AUD-01
./scripts/apply-baseline.ps1 -TenantName contoso -Controls EXO-03,SPO-02,SPO-05,AUD-01 -Apply
```

**Done when:** a new export shows those controls as PASS.

#### Step 4. Stage the risky settings

For forwarding, SMTP AUTH, sharing, Teams external access and consent, find who is affected, tell them, then go pilot, wave, everyone.

```bash
# Run queries/Q-06 and queries/Q-01 in Log Analytics first, then apply one ring at a time
./scripts/apply-baseline.ps1 -TenantName contoso -Controls EXO-01,EXO-02 -Apply
```

**Done when:** the pilot ring had no open tickets for a week and the next ring is approved.

#### Step 5. Record exceptions

Anything the business must keep goes in the register, using `templates/exception-request.md` and `runbooks/04-handle-exceptions.md`.

```bash
python3 scripts/check_baseline.py config/baseline-standard.json m365-settings.json --exceptions exception-register.csv --fail-on High
```

**Done when:** every FAIL on a needed setting is an EXCEPTION with an owner and a date, or has a scheduled fix.

#### Step 6. Review drift monthly

Collect each month and compare with the last export. Follow `runbooks/05-monthly-drift-review.md`.

```bash
python3 scripts/compare_exports.py config/baseline-standard.json last-month.json this-month.json
```

**Done when:** every regression has an owner and an outcome, and the report is stored.

<!-- rollout:end -->

## Verify

Run the checks on the sample data. These are the real outputs.

The consistency checker:

```text
CHECK   TARGET                RESULT  DETAIL
------  --------------------  ------  --------------------------------------
CHK-01  34 controls           PASS    all controls complete
CHK-02  6 areas               PASS    IDs unique and prefixed
CHK-03  collector and sample  PASS    every setting is collected and sampled
CHK-04  apply-baseline.ps1    PASS    22 scripted, 12 manual
CHK-05  5 query ids           PASS    all named queries exist
CHK-06  exception policy      PASS    9 required fields, max 180 days
CHK-07  sample results        PASS    34 statuses match the expected file
CHK-08  README paths          PASS    every path in the README exists
CHK-09  long dashes           PASS    none found

9 passed, 0 failed
```

The baseline check, with the exception register applied as of 2026-12-14:

```text
Contoso (synthetic), collected 2026-12-14T09:00:00Z, checked as of 2026-12-14

CONTROL   SEVERITY  STATUS       TITLE
--------  --------  -----------  ------------------------------------------------------------------------------------
EXO-01    High      FAIL         Automatic external forwarding is blocked
EXO-02    High      EXCEPTION    SMTP AUTH client submission is disabled for the organisation
EXO-03    Medium    PASS         Modern authentication is enabled for Exchange Online
EXO-04    Medium    FAIL         Every accepted domain signs mail with DKIM
EXO-05    High      FAIL         Every accepted domain publishes DMARC at quarantine or reject
EXO-06    High      PASS         No mail flow rule skips spam filtering or forwards outside
EXO-07    Medium    FAIL         A preset security policy is applied to all mailboxes
EXO-08    Medium    FAIL         Few mailboxes keep POP or IMAP enabled
SPO-01    High      PASS         Tenant sharing is no wider than new and existing guests
SPO-02    Medium    FAIL         The default sharing link is not an Anyone link
SPO-03    Medium    PASS         Anyone links, where allowed, expire within 30 days
SPO-04    Medium    FAIL         External sharing is limited to named partner domains
SPO-05    Medium    PASS         Guests must sign in with the account they were invited with
SPO-06    Medium    FAIL         External user access expires within 60 days
SPO-07    High      PASS         Legacy authentication protocols are off for SharePoint
SPO-08    Medium    PASS         OneDrive sharing is no wider than SharePoint sharing
SPO-09    Low       PASS         External users cannot reshare items they do not own
SPO-10    High      FAIL         Unmanaged devices get limited or no access to SharePoint
TEAMS-01  Medium    FAIL         Teams external access is limited to named domains
TEAMS-02  Medium    PASS         Teams accounts that are not managed by an organisation are blocked
TEAMS-03  Medium    PASS         Anonymous users cannot start a meeting
TEAMS-04  Medium    FAIL         Only people from your organisation skip the meeting lobby
TEAMS-05  Low       FAIL         Third-party cloud storage is off in the Teams client
EXT-01    Medium    PASS         Only admins and guest inviters can invite guests
EXT-02    Medium    PASS         Guests have limited or restricted directory access
EXT-03    Low       FAIL         Microsoft 365 group and team creation is limited to a named group
DEF-01    Critical  PASS         Security defaults or a Conditional Access MFA policy protects every user
DEF-02    High      FAIL         Users can consent only to verified, low-risk apps
DEF-03    Medium    PASS         An admin consent workflow is enabled
AUD-01    Critical  PASS         Unified audit log ingestion is on
AUD-02    Medium    FAIL         No mailbox bypasses mailbox auditing
AUD-03    Medium    FAIL         Alert policies exist for forwarding rules, admin elevation and external file sharing
AUD-04    Medium    PASS         Audit records are kept for at least 180 days
AUD-05    Medium    NOT CHECKED  Entra sign-in and audit logs are sent to a Log Analytics workspace

AREA   NAME                         SCORE
-----  ---------------------------  -----
EXO    Exchange Online              25.0
SPO    SharePoint and OneDrive      59.1
TEAMS  Microsoft Teams              44.4
EXT    External collaboration       80.0
DEF    Secure defaults and consent  70.0
AUD    Audit and logging            63.6

CONTROL   EXCEPTION NOTE
--------  -----------------------------------------------------
EXO-02    EX-001 until 2027-03-30, owner IT Operations
SPO-04    EX-002 does not apply: expired on 2026-09-30
SPO-09    stale exception EX-003: the control passes, remove it
TEAMS-05  EX-004 does not apply: owner is empty

EXCEPTION  CONTROL   STATE    DETAIL
---------  --------  -------  ----------------------------------------
EX-001     EXO-02    ACTIVE   ok
EX-002     SPO-04    EXPIRED  expired on 2026-09-30
EX-003     SPO-09    STALE    the control passes, remove the exception
EX-004     TEAMS-05  INVALID  owner is empty

16 pass, 16 fail, 1 exception, 1 not checked
baseline score 51.9 (Weak)
```

Sixteen controls pass, sixteen fail, one is covered by an exception and one is not checked, which gives a score of 51.9 and a rating of Weak. The sample was built so each result can be traced. EXO-02 is an EXCEPTION because EX-001 is complete, within 180 days and unexpired. SPO-04 fails because EX-002 ended on 2026-09-30. TEAMS-05 fails because EX-004 has no owner. SPO-09 passes, so EX-003 is flagged as stale. AUD-05 is NOT CHECKED because the export has no value for the diagnostic setting, and it is left out of the score. The score counts only PASS, so an exception is open risk until the setting is fixed.

The drift comparison between the export from four weeks earlier and the current one:

```text
old: 2026-11-16T09:00:00Z   new: 2026-12-14T09:00:00Z

CONTROL   SEVERITY  BEFORE  AFTER  CHANGE     SETTING
--------  --------  ------  -----  ---------  ------------------------------------------------------------------------------------------
EXO-01    High      PASS    FAIL   REGRESSED  Off -> Automatic
EXO-04    Medium    FAIL    FAIL   CHANGED    2 item(s): contoso-events.example, contoso-legacy.example -> 1 item(s): contoso-events....
EXO-08    Medium    FAIL    FAIL   CHANGED    21.0 -> 12.4
SPO-04    Medium    PASS    FAIL   REGRESSED  AllowList -> None
TEAMS-03  Medium    FAIL    PASS   IMPROVED   True -> False
TEAMS-04  Medium    PASS    FAIL   REGRESSED  EveryoneInCompany -> Everyone
AUD-02    Medium    FAIL    FAIL   CHANGED    1 item(s): svc-archive@contoso.example -> 2 item(s): svc-archive@contoso.example, svc-s...
AUD-03    Medium    PASS    FAIL   REGRESSED  3 item(s): Creation of forwarding/redirect rule, Elevation of Exchange admin privilege,...

4 regressed, 1 improved, 3 changed
```

The comparer exits with 1 when a control regressed, so a scheduled pipeline can raise a ticket from it.

Checking the checker: adding an exception for DEF-01 to a copy where that Critical control fails leaves it FAIL and marks the record `INVALID  Critical controls cannot have an exception`. Running the same sample as of 2027-03-15 shows EX-001 as `ACTIVE  expires in 15 days`, and as of any date after 2027-03-30 the control returns to FAIL. Changing one status in a copy of the expected file makes the validator print `CHK-07  sample results  FAIL  EXO-01 FAIL != PASS`. Running with `--fail-on High` exits with 1 on the sample, because High controls fail.

On a real tenant, the baseline is working when each evidence line matches the admin centre, the NOT CHECKED list is short and explained, every EXCEPTION has a live owner and date, and the monthly comparison shows no regression without a change record.

## Folder contents

| Path | What it is |
|---|---|
| `config/baseline-standard.json` | 34 controls, framework references, fixes, rollout type, owners, scoring and the exception policy |
| `data/m365-settings.sample.json` | Synthetic tenant export with deliberate weaknesses |
| `data/m365-settings.previous.sample.json` | The same tenant four weeks earlier, for the drift comparison |
| `data/exception-register.sample.csv` | Four exceptions: active, expired, invalid and stale |
| `data/expected-results.json` | The statuses the checker must give on the sample data |
| `queries/Q-01` to `Q-06` | Forwarding rules, external sharing, admin setting changes, guest invitations, audit ingestion gaps and legacy protocol use |
| `scripts/export-settings.ps1` | Read-only collector. Not run |
| `scripts/apply-baseline.ps1` | Preview-first apply script. Saves old values and puts them back with `-Undo`. Not run against a tenant |
| `scripts/check_baseline.py` | Scores an export and applies the exception register |
| `scripts/compare_exports.py` | Month-to-month drift comparison |
| `scripts/validate_baseline.py` | Keeps the standard, scripts, queries, sample data and README in step |
| `scripts/make_sample_data.py` | Regenerates the synthetic files |
| `scripts/run-sample-checks.sh` | Runs everything on the sample data |
| `runbooks/` | Agree the baseline, collect and check, roll out by ring, handle exceptions, monthly drift review |
| `templates/` | Exception request, change record, user notice and monthly review |
| `docs/baseline-notes.md` | Gotchas: renamed properties, moving defaults, Anyone links, unmanaged devices, DMARC, licences |

## Design decisions

| Decision | Reason |
|---|---|
| One standard file feeds the checker, the apply script, the comparer and the validator | Settings written in four places drift apart. The validator fails when they disagree. |
| Each control has one setting and one rule | A control that is a bundle of five settings cannot be passed or failed. Small controls are easy to explain and to except. |
| NOT CHECKED is outside the score | A setting the collector could not read must never look like a pass or hide a real weakness. |
| An exception still counts as open risk | The score then falls only when settings are fixed, not when paperwork is filed. |
| Exceptions expire by themselves, last 180 days at most and cannot cover Critical controls | A permanent exception is just a different baseline. Expiry forces a decision, and Critical controls (audit log, MFA) are the ones an attacker needs. |
| Stale exceptions are reported | A register that only grows becomes noise. |
| Controls are marked safe or staged | Turning off SMTP AUTH or forwarding can stop a printer or a mailbox rule. Staged controls get a query, a notice and a pilot ring first. |
| The apply script previews by default | Production values are the default, and a mistaken run in a lab or on the wrong tenant changes nothing. |
| Decisions are manual | Partner domains, DNS, recipient scope and reviewers need a person. A script that guesses is worse than a runbook. |
| The collector asks only for read access and takes unknowable facts as inputs | The export cannot change the tenant, and retention or diagnostic settings are not always readable. |
| Drift comparison ignores exceptions | A setting someone changed should show up even when an exception hides the failure. |
| Evidence is text with a setting name and a value | Text can be diffed, stored and checked. Screenshots go stale and often show names. |

## Checklist

- [ ] The standard is signed off, owners and the exception approver are named, and the pilot ring exists
- [ ] The collector ran in a lab tenant first and its output matches the shape of the sample file
- [ ] Every FAIL was opened in the admin centre and the evidence line matched
- [ ] Q-06 and Q-01 were run, and the people who use SMTP AUTH, POP, IMAP or forwarding were told
- [ ] The apply script was previewed, and each change has a change record with a rollback
- [ ] Safe controls were applied together, and staged controls went through the pilot ring for a week
- [ ] Every exception has an owner, an approver, a compensating control and an end date within 180 days
- [ ] The apply script, the register and the exports are stored outside any public repository
- [ ] The monthly comparison is scheduled and a regression raises a ticket
- [ ] Audit logging is on, retention meets the policy and the sign-in logs reach a workspace

## Going further

- Add the identity controls from project 25 into the same monthly report, so one score covers identity and Microsoft 365.
- Add sensitivity label and encryption controls once project 27 is in place, and DLP and retention controls from project 28.
- Feed the audit alert policies into Sentinel with the detections from projects 24 and 34, so a changed baseline setting raises an incident.
- Run the checker and the comparer from a scheduled pipeline, and open a ticket when a control regresses or an exception is about to expire.
- Add a control for each new Microsoft 365 default that changes, and retire a control when Microsoft enforces it.
- Map the controls to a customer's own control framework in the standard, and use project 37 to turn the results into an audit evidence pack.
