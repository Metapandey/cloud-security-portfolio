# 28. Purview DLP, retention and oversharing reduction

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 28: Purview DLP, retention and oversharing reduction. DLP that starts in test mode and reaches enforcement ring by ring, retention with named reviewers, a ranked list of overshared sites and a repeatable guest access investigation" width="100%"></p>

A kit for stopping sensitive data leaving a Microsoft 365 tenant by mistake, keeping and deleting records on purpose, and shrinking the number of sites that more people can reach than should. It holds a data protection standard of 25 controls, four DLP policies with nine rules, three retention policies and four retention labels, a read-only collector, a checker that scores a tenant export and applies an exception register, a preview-first script that builds the policies in test mode, a test runner with 27 cases that also writes a lab sheet, an oversharing report that ranks sites from a sharing inventory, five KQL queries, four content searches for eDiscovery, six runbooks, six templates and a note on gotchas.

All names, IDs and data in this folder are placeholders or synthetic. Nothing here comes from a real customer, and the tenant is a made-up `contoso.example` with an all-zero tenant ID. The card numbers in the test cases are well-known test numbers and every other identifier is invented. Terraform and Bicep are not used, because DLP, retention and sharing settings are Microsoft Purview and SharePoint tenant settings and not Azure resources. The Python tools were run on the sample data and their real output is in the Verify section, the JSON files were parsed, the Python files passed `py_compile` and the shell script passed `bash -n`. The checker, the test runner and the validator were also run against modified copies, and they failed as they should. The PowerShell scripts are parsed and linted in this repository's GitHub Actions, but have not been run against a live tenant. They follow the cmdlet documentation, so expect to fix names in a lab. The KQL and the content searches were not run against a workspace or a tenant. The test runner is a model of the standard and not of Microsoft Purview, so only the lab sheet shows what a tenant does. Check these in a lab before you trust them: the shape of `ContentContainsSensitiveInformation` and how a label condition is attached to a rule, the `NotifyUser` values, the property names of `Get-SPOTenant`, the retention label cmdlets, the way the collector reads `WhenChangedUTC` as the mode date, and the audit `ActionType` and `PolicyDetails` names in the queries. Test in a lab tenant before you run anything against a customer.

## Overview

Most tenants have the same three problems. Sensitive data such as card numbers, customer records and patient details moves by email, chat and shared links with nothing checking it. Nobody can say how long chat or mail is kept, or who decided. And over the years, sites collected Anyone links, company-wide links and guest accounts, so a file meant for one team can be opened by hundreds of people. Each problem is easy to ignore until an auditor, a customer or a leak makes it urgent.

This project treats the three as one programme with one standard. The standard holds four sensitive information types (payment card, customer account number, national ID, patient reference), four DLP policies that say what happens when each type leaves the company, the retention policies and labels that say how long records live, and the limits that decide when a site counts as overshared. On top sit 25 controls in five areas: DLP policies, retention, sharing and oversharing, discovery and investigation, and audit and operations. Each control names the setting, the rule, ISO 27001, SOC 2 and HIPAA references, the fix and whether it is safe to apply at once or needs a staged rollout.

| Data | Sent or shared outside | Sent or shared inside |
|---|---|---|
| One payment card | Blocked, the user may override with a written reason, alert raised | Policy tip only |
| Ten or more payment cards | Blocked, no override, high alert | Policy tip only |
| Three or more customer account numbers, or a national ID | Blocked, the user may override with a reason, alert raised | Allowed |
| A patient reference | Blocked, no override, high alert | Policy tip only |
| A file with a Highly Confidential label (project 27) | Blocked, no override, high alert | Allowed |

Four tools make the standard testable and useful. The checker reads one export of a tenant and gives each control PASS, FAIL, EXCEPTION or NOT CHECKED. A control with no data is NOT CHECKED and left out of the score, so a collection gap never looks like a pass. The exception register is where the business argues for a setting it needs, and a record is valid only with an owner, an approver, a compensating control and an end date within 180 days. The test runner takes 27 cases such as "a card number with the word visa sent outside is held for a reason" and "a patient reference in a chat with a guest is blocked", and runs them against the standard. The same cases are written out as a lab sheet, so a person can repeat them with a test user in a real tenant. The oversharing report takes one row per site and ranks them, so the first week of clean-up goes to the sites that hold sensitive data and are open to Anyone links or the whole company.

### At a glance

| | |
|---|---|
| **Scenario** | A mid-size tenant has no DLP, or has policies nobody has tuned. Chat and mail are never deleted. Sites have Anyone links, company-wide links and old guests. The business wants sensitive data to stop leaving by accident, records kept for a defined time, and a list of what to clean up first, with evidence for an auditor. |
| **Use it when** | You need DLP that starts in test mode and reaches enforcement ring by ring, a retention scheme with named reviewers, a ranked list of overshared sites, and a repeatable way to investigate guest access and external sharing. |
| **Look elsewhere when** | You want the label scale that DLP reads (project 27). You want tenant mail, sharing and audit baselines (project 26). You want to test what Copilot should and should not surface (projects 29 and 30). You want Conditional Access for unmanaged devices (projects 17 and 18). You want device and endpoint settings (project 32). You want detections and playbooks for suspicious sharing (projects 24 and 34), incident handling (project 38) or an audit evidence pack (project 37). |
| **You get** | `config/dlp-standard.json` with four types, four policies, retention settings, an oversharing model and 25 controls, a read-only collector, a checker with an exception register, a preview-first build script, a test runner with 27 cases that also writes a lab sheet, an oversharing report, a consistency validator, synthetic tenant data, five KQL queries, four content searches, six runbooks, six templates and a note on gotchas. |
| **Main tools** | Microsoft Purview DLP, retention labels and policies, Content Explorer and eDiscovery, SharePoint Online sharing settings, Security and Compliance PowerShell, KQL for Microsoft Sentinel and Defender XDR, Python 3 (standard library only), Bash |
| **Effort** | An hour to run the sample checks and read the standard. A day to build and test the policies in a lab tenant. Four to eight weeks to reach enforcement in a mid-size tenant, most of it spent reading test-mode matches, tuning and talking to site owners rather than running commands. After that, an hour a month for the review. |

## Where it is used

- Banking and financial-services teams that must stop card data, account numbers and customer files leaving by mail or chat, and show an auditor which rule fired and who overrode it
- Healthcare organisations that must keep patient details inside the company and keep a clear record of who shared what with whom
- Hospitality businesses with many suppliers and agencies, where guests pile up on project sites and need to be reviewed and expired
- Legal and professional-services firms that keep client records for a fixed period and need holds, searches and a clean case record when a matter starts
- Managed service providers that want one starting standard for every customer tenant, with the exceptions recorded per customer

## My work on this

This folder is a generic rebuild. The real work covered:

- I put DLP in place for banking, financial-services and hospitality customers across Exchange, SharePoint, OneDrive and Teams
- I used Content Explorer to find where PII and PHI sat before writing rules
- I ran eDiscovery searches with KQL
- I investigated guest access and external sharing
- I worked on retention and on reducing oversharing
- This ran in production in those sectors

Not in this folder: any customer policy, rule, sensitive information type, retention period, site name, guest list, search, case, report or export, and any screenshots. The policies, thresholds, sensitive data patterns, risk weights and test cases here are a generic reconstruction, and every name and number in the sample data is an example.

## What it builds

- `config/dlp-standard.json`, the standard: four sensitive information types, four DLP policies with nine rules, three retention policies, four retention labels, the oversharing model (weights, thresholds, tiers and actions) and 25 controls with the rule, reason, ISO 27001 / SOC 2 / HIPAA references, fix, scripted or manual, rollout type, owner and effort
- `scripts/export-dlp-config.ps1`, a read-only collector for DLP policies and rules, retention, eDiscovery cases, two role groups and the sharing settings, which writes the export (not run)
- `scripts/check_dlp.py`, which scores an export, applies the exception register and writes a text table, JSON and a Markdown report
- `scripts/dlp_tests.py`, which runs the test cases against the standard and writes the lab sheet
- `scripts/oversharing_report.py`, which ranks the sites in a sharing inventory and gives the first action for each
- `scripts/publish-dlp.ps1`, which creates the DLP policies in test mode, the retention policies (disabled when they delete) and labels, and sets the sharing settings you name, and runs only with `-Apply` (not run)
- `scripts/validate_dlp.py`, which fails when the standard, collector, build script, queries, sample data, test cases and README disagree
- `scripts/make_sample_data.py`, which regenerates the synthetic export, the exception register and the sharing inventory, and builds the ideal export the validator uses
- `data/`, a made-up tenant with deliberate weaknesses, a four-row exception register, a 20 site sharing inventory, the statuses the checker must give and 27 test cases
- `queries/Q-01` to `Q-05`, KQL for DLP matches, overrides, Anyone links, guest invites and external shares, and policy changes
- `searches/S-01` to `S-04`, eDiscovery content search queries for outside mail with cards, site files with account numbers, Teams messages with patient references and a leaver's outside traffic
- Six runbooks, six templates, a lab test sheet and `docs/dlp-notes.md`

## Architecture

[![DLP export and Protection standard feed Review policy scope. Output and review paths show Protection score and Unverified setting.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 28` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Test label conditions and reporting in simulation mode before enforcement.

### Reference design


```mermaid
flowchart LR
    STD[dlp-standard.json: types, policies, retention, oversharing model, controls] --> PUB[publish-dlp.ps1: preview, then -Apply]
    PUB --> TEST[DLP policies in test mode]
    TEST -->|read the matches, then -Enforce| ENF[DLP policies enforcing by ring]
    PUB --> RET[Retention policies and labels, deletes disabled until enabled]
    PUB --> TEN[Sharing settings, only the ones you name]
    TNT[Tenant, read access] -->|export-dlp-config.ps1| EXP[dlp-export.json]
    EXP --> CHK[check_dlp.py]
    STD --> CHK
    REG[exception-register.csv] --> CHK
    CHK --> REP[Score by area, open findings, register health]
    STD --> TST[dlp_tests.py: 27 cases]
    TST --> SHEET[Lab sheet for a test user]
    INV[sharing-inventory.csv: one row per site] --> OVR[oversharing_report.py]
    STD --> OVR
    OVR --> RANK[Sites ranked, first action and owner for each]
    LOGS[CloudAppEvents, OfficeActivity, AuditLogs] -->|Q-01 to Q-05| REP
    CE[Content Explorer and eDiscovery] -->|searches S-01 to S-04| CASE[Investigation case note]
    STD -->|validate_dlp.py| OK[Standard, scripts, queries and samples agree]
```

## Life of one outbound message

```mermaid
flowchart TD
    A[User sends mail, posts in Teams or shares a file] --> B{Any DLP policy covers this location?}
    B -->|no| Z[Sent]
    B -->|yes| C{Recipient outside the company?}
    C -->|no| D{Rule for inside traffic matches?}
    D -->|yes| E[Policy tip, logged]
    D -->|no| Z
    C -->|yes| F{Sensitive type found at the rule confidence and count, or a top label?}
    F -->|no| Z
    F -->|yes| G{Policy mode}
    G -->|Test| H[Logged only, nothing blocked]
    G -->|Enable| I{Rule action}
    I -->|block| J[Blocked, alert raised, user told]
    I -->|block with override| K{User gives a reason?}
    K -->|no| L[Blocked, user told]
    K -->|yes| M[Sent, reason and alert logged, read in Q-02]
```

## Use

Run the checks on the sample data first. They need only Python 3:

```bash
./scripts/run-sample-checks.sh
```

That runs the commands below:

```bash
python3 scripts/validate_dlp.py config/dlp-standard.json
python3 scripts/check_dlp.py config/dlp-standard.json data/dlp-export.sample.json --exceptions data/exception-register.sample.csv --as-of 2026-12-14
python3 scripts/dlp_tests.py config/dlp-standard.json data/dlp-test-cases.sample.json
python3 scripts/oversharing_report.py config/dlp-standard.json data/sharing-inventory.sample.csv --top 10
```

The sample tenant is made up. It has the four policies of the standard with these weaknesses: the customer PII policy covers only mail and SharePoint, is scoped to one group and has one rule at confidence 65, the patient policy has been in test mode since September, the Teams retention policy covers chat but not channel messages, a finance record label deletes with no review, the patient record label is not published, Anyone links are allowed with no expiry, the default sharing link is company-wide, guests last 180 days, the eDiscovery Manager group has nine members, one old case was never reviewed and the labelled content policy has no help link. It gives a mix of results: passes for justification on overrides, retention of mail, the people picker and the audit log, failures for coverage, test mode, retention and sharing, one active exception, one expired exception, one invalid exception and one stale exception. The sample inventory has 20 sites, with Anyone links on nine of them.

### Run it on a lab tenant

Production values are the default, and nothing is written until you ask. The build script prints the command for each policy and changes the tenant only with `-Apply`. DLP policies start in test mode without notices, so they log matches and block nothing. Retention policies that delete are created disabled. Sharing settings run only when named. With `-Apply` and a policy, the script refuses to run until you give a real alert address.

```powershell
./scripts/publish-dlp.ps1 -Policies DLP-P1,DLP-P2,DLP-P3 -AlertAddress soc@contoso-lab.example                         # preview
./scripts/publish-dlp.ps1 -Policies DLP-P1,DLP-P2,DLP-P3 -AlertAddress soc@contoso-lab.example -Apply                  # test mode
./scripts/publish-dlp.ps1 -Policies DLP-P1 -PilotGroup dlp-lab@contoso-lab.example -AlertAddress soc@contoso-lab.example -Apply
./scripts/publish-dlp.ps1 -Retention -ReviewerEmail records@contoso-lab.example -Apply                                   # deletes stay disabled
./scripts/publish-dlp.ps1 -TenantControls SHR-02,SHR-03,SHR-04 -Apply                                                    # three sharing settings
```

Create the custom sensitive information types first (patterns are in `docs/dlp-notes.md`), or the script skips the rules that use them and says so. The labelled content policy needs the labels from project 27 and is skipped when they are missing. Then collect and check the tenant. The collector only reads, and the export holds real policy, group and site names, so keep it out of repositories.

```powershell
./scripts/export-dlp-config.ps1 -TenantName contoso -OutFile dlp-export.json
```

```bash
python3 scripts/check_dlp.py config/dlp-standard.json dlp-export.json --markdown report.md
```

Pass `-DlpAlertsToWorkspace` to the collector only if you have confirmed that DLP alerts reach Microsoft Sentinel, otherwise OPS-02 is NOT CHECKED. Pass `-HelpUrl` only after you have checked that every policy tip links to that page, otherwise OPS-03 is NOT CHECKED.

### Rank the sites

Build a sharing inventory with the columns of `data/sharing-inventory.sample.csv` from your own reports, then run the report. The weights and tiers live in the standard, so a change is one edit and one review.

```bash
python3 scripts/oversharing_report.py config/dlp-standard.json sharing-inventory.csv --csv ranked.csv --markdown report.md
```

### Run the lab sheet

The test runner is a model. To see what the tenant does, write the sheet and run every case by hand with a test user and a mailbox you own.

```bash
python3 scripts/dlp_tests.py config/dlp-standard.json data/dlp-test-cases.sample.json --sheet templates/lab-test-sheet.md
```

### Run the evidence queries and searches

Run each file in `queries/` in the workspace that holds the audit data, and save the output with the date. Run `queries/Q-01-dlp-matches-by-policy-and-day.kql` every week while policies are in test mode, and `queries/Q-03-anyone-links-created.kql` before you turn Anyone links off. The files in `searches/` are content search queries for eDiscovery, not workspace queries. Run them under a case, with the site, people and dates set.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 28: Find the sensitive data, Build and simulate, Enforce ring by ring, Reduce oversharing, Investigate sharing, Review monthly" width="100%"></p>

#### Step 1. Find the sensitive data

Agree the data types, test the custom types in a lab and use Content Explorer to see where the hits are. Build the sharing inventory and rank it. Follow `runbooks/01-find-the-sensitive-data.md`.

```bash
python3 scripts/oversharing_report.py config/dlp-standard.json sharing-inventory.csv --top 15
```

**Done when:** the types are tested in the lab, the sites with the most hits are known and the inventory file is built for the real tenant.

#### Step 2. Build and simulate

Run the model, write the lab sheet, create the policies in test mode and run every case with a test user. Follow `runbooks/02-build-and-simulate.md`.

```bash
python3 scripts/dlp_tests.py config/dlp-standard.json data/dlp-test-cases.sample.json
python3 scripts/dlp_tests.py config/dlp-standard.json data/dlp-test-cases.sample.json --sheet templates/lab-test-sheet.md
```

```powershell
./scripts/publish-dlp.ps1 -Policies DLP-P1,DLP-P2,DLP-P3 -AlertAddress soc@contoso-lab.example          # preview
./scripts/publish-dlp.ps1 -Policies DLP-P1,DLP-P2,DLP-P3 -AlertAddress soc@contoso-lab.example -Apply   # test mode
```

**Done when:** every lab case passes or has a known gap note with an owner, and two weeks of matches in test mode were read and tuned.

#### Step 3. Enforce ring by ring

Send the user notice, enforce a separate pilot policy for the pilot group, watch for a week, then enforce the full policy and remove the pilot one. Patient data and top labels go first. Follow `runbooks/03-enforce-by-ring.md`.

```powershell
./scripts/publish-dlp.ps1 -Policies DLP-P3 -PilotGroup dlp-lab@contoso-lab.example -AlertAddress soc@contoso-lab.example -Enforce -Apply
```

**Done when:** every policy is in Enable mode for all users, or has an active exception with an owner and a date.

#### Step 4. Reduce oversharing

Send each owner the first action from the report, work the Critical and High tiers, then set the tenant defaults so the problem does not grow back. Follow `runbooks/04-reduce-oversharing.md`.

```powershell
./scripts/publish-dlp.ps1 -TenantControls SHR-02,SHR-03,SHR-04 -Apply
./scripts/publish-dlp.ps1 -TenantControls SHR-01 -Apply     # existing Anyone links stop working
```

**Done when:** no Critical site is open, every High site has an owner and a date, and the tenant defaults are set.

#### Step 5. Investigate sharing

Open a case note, run the guest and link queries, search for what was shared, check what DLP saw and decide the action. Follow `runbooks/05-investigate-sharing.md`.

```text
queries/Q-04-guest-invites-and-external-shares.kql
searches/S-02-site-files-with-customer-accounts.kql
```

**Done when:** the question is answered with saved evidence, every action has an owner and a date, and the case is closed or on the review list.

#### Step 6. Review monthly

Collect the tenant, check it, rebuild the inventory, run the five queries and re-run the test cases. Record exceptions with an owner and an end date. Follow `runbooks/06-exceptions-and-monthly-review.md`.

```powershell
./scripts/export-dlp-config.ps1 -TenantName contoso -OutFile dlp-export.json
```

**Done when:** every regression has an owner and an outcome, and the report is stored.

<!-- rollout:end -->

## Verify

Run the checks on the sample data. These are the real outputs.

The consistency checker:

```text
CHECK   TARGET                        RESULT  DETAIL
------  ----------------------------  ------  -------------------------------------------------
CHK-01  25 controls                   PASS    all controls complete
CHK-02  5 areas                       PASS    IDs unique and every check is used
CHK-03  4 types, 4 policies, 9 rules  PASS    types, policies, rules and retention agree
CHK-04  collector and sample          PASS    every exported property is collected
CHK-05  publish-dlp.ps1               PASS    6 tenant, 15 from the standard, 4 manual
CHK-06  5 query ids, 4 searches       PASS    all named queries exist and searches have headers
CHK-07  design self-check             PASS    the standard passes all 25 of its own controls
CHK-08  sample results                PASS    25 statuses match the expected file
CHK-09  exception policy              PASS    9 required fields, max 180 days
CHK-10  27 test cases                 PASS    25 pass, 2 known gap
CHK-11  sharing inventory             PASS    20 sites rank inside the cap
CHK-12  README paths                  PASS    every path in the README exists
CHK-13  long dashes                   PASS    none found

13 passed, 0 failed
```

The data protection check, with the exception register applied as of 2026-12-14:

```text
Contoso (synthetic), collected 2026-12-14T09:00:00Z, checked as of 2026-12-14

CONTROL  SEVERITY  STATUS       TITLE
-------  --------  -----------  ----------------------------------------------------------------------------------------------
DLP-01   High      FAIL         Every required type of sensitive data has a policy on Exchange, SharePoint, OneDrive and Teams
DLP-02   High      FAIL         No policy stays in test mode for more than 30 days
DLP-03   Medium    FAIL         Enforcing rules need a confidence of 75 or more
DLP-04   High      FAIL         Cards and patient data are blocked or held for override when sent outside
DLP-05   Medium    PASS         An override needs a written justification
DLP-06   Medium    PASS         Enforcing rules tell the user with a policy tip
DLP-07   Medium    PASS         Enforcing rules that block raise an alert for the compliance team
DLP-08   High      EXCEPTION    Enforcing policies cover all users, not a pilot group
RET-01   High      FAIL         Teams chats and channel messages have a retention policy of 730 days or less
RET-02   High      PASS         Mailboxes have a retention policy
RET-03   Medium    PASS         Every retention label has a period and an action
RET-04   Medium    FAIL         Record labels that delete go through a disposition review
RET-05   Medium    FAIL         Every retention label is published or applied automatically
RET-06   Medium    PASS         Nothing is deleted sooner than 365 days
SHR-01   High      FAIL         Anyone links are off, or expire within 30 days
SHR-02   High      FAIL         The default sharing link goes to specific people
SHR-03   High      PASS         Everyone except external users is not offered in the people picker
SHR-04   Medium    FAIL         Guest access expires within 90 days
SHR-05   Low       PASS         External sharing is limited to a list of domains
DSC-01   Medium    FAIL         No eDiscovery case stays open for a year without a review
DSC-02   Medium    PASS         Few people can open Content Explorer
DSC-03   Medium    FAIL         Few people can run eDiscovery searches
OPS-01   Critical  PASS         Unified audit log ingestion is on
OPS-02   Medium    NOT CHECKED  DLP alerts reach a Log Analytics workspace
OPS-03   Low       FAIL         Every DLP policy links to the user guidance

AREA  NAME                           SCORE
----  -----------------------------  -----
DLP   Data loss prevention policies  30.0
RET   Retention                      50.0
SHR   Sharing and oversharing        33.3
DSC   Discovery and investigation    33.3
OPS   Audit and operations           83.3

CONTROL  EXCEPTION NOTE
-------  --------------------------------------------------------
DLP-08   EX-001 until 2027-03-30, owner Contact Centre Operations
RET-06   stale exception EX-003: the control passes, remove it
SHR-02   EX-002 does not apply: expired on 2026-09-30
SHR-04   EX-004 does not apply: owner is empty

EXCEPTION  CONTROL  STATE    DETAIL
---------  -------  -------  ----------------------------------------
EX-001     DLP-08   ACTIVE   ok
EX-002     SHR-02   EXPIRED  expired on 2026-09-30
EX-003     RET-06   STALE    the control passes, remove the exception
EX-004     SHR-04   INVALID  owner is empty

10 pass, 13 fail, 1 exception, 1 not checked
data protection standard score 41.4 (Weak)
```

Ten controls pass, thirteen fail, one is covered by an exception and one is not checked, which gives a score of 41.4 and a rating of Weak. The sample was built so each result can be traced. DLP-08 is an EXCEPTION because EX-001 is complete, within 180 days and unexpired. SHR-02 fails because EX-002 ended on 2026-09-30. SHR-04 fails because EX-004 has no owner. RET-06 passes, so EX-003 is flagged as stale. OPS-02 is NOT CHECKED because the export has no value for the workspace setting, and it is left out of the score. The score counts only PASS, so an exception is open risk until the setting is fixed. One cause often breaks two controls: the patient policy sitting in test mode fails DLP-02 because it has been there for 90 days and DLP-04 because nothing enforces the block for patient data.

The test cases, run against the standard:

```text
CASE  STATUS     ACTION         AUDIENCE  OUTCOME                     ALERT   TITLE
----  ---------  -------------  --------  --------------------------  ------  ------------------------------------------------------------
T-01  PASS       send_email     external  blocked_override_available  Medium  One payment card with a supporting word, sent outside
T-02  PASS       send_email     external  allowed_override_logged     Medium  The same email with a written reason
T-03  PASS       send_email     external  allowed                     -       A valid card number with no supporting word
T-04  PASS       send_email     external  allowed                     -       Sixteen digits that fail the card checksum
T-05  PASS       send_email     external  blocked                     High    Ten payment cards sent outside
T-06  PASS       send_email     external  blocked_override_available  Medium  Nine payment cards sent outside
T-07  PASS       send_email     internal  allowed_with_tip            -       A payment card sent inside the company
T-08  PASS       send_email     external  blocked_override_available  Medium  Three customer account numbers sent outside
T-09  PASS       send_email     external  allowed                     -       Two customer account numbers sent outside
T-10  PASS       share_file     internal  allowed                     -       Three customer account numbers shared inside the company
T-11  PASS       send_email     external  blocked_override_available  High    A national ID with a supporting word, sent outside
T-12  PASS       send_email     external  allowed                     -       A national ID with no supporting word
T-13  PASS       send_email     external  blocked                     High    A patient reference with a supporting word, sent outside
T-14  PASS       send_email     external  allowed                     -       A patient reference with no supporting word
T-15  PASS       teams_message  internal  allowed_with_tip            -       A patient reference in a Teams chat inside the company
T-16  PASS       teams_message  external  blocked                     High    A patient reference in a Teams chat with a guest
T-17  PASS       share_file     external  blocked_override_available  Medium  A card number in a file shared with an outside guest
T-18  PASS       onedrive_file  external  blocked                     High    A patient reference in OneDrive shared outside
T-19  PASS       share_file     external  blocked                     High    A Highly Confidential file shared outside, no sensitive text
T-20  PASS       share_file     external  blocked                     High    A Named Recipients file shared outside
T-21  PASS       share_file     external  allowed                     -       A Confidential file with no sensitive text shared outside
T-22  PASS       share_file     internal  allowed                     -       A Highly Confidential file shared inside the company
T-23  PASS       send_email     external  audit_only                  -       Patient policy in test mode without notices
T-24  PASS       send_email     external  allowed_with_tip            -       Patient policy in test mode with notices
T-25  PASS       send_email     external  blocked                     High    A card and a patient reference in one email
T-26  KNOWN GAP  share_file     external  allowed                     -       A scanned PDF with a card number and no text layer
T-27  KNOWN GAP  send_email     external  allowed                     -       A password protected zip with card numbers

CASE  DETAIL                                                                                                                       KNOWN GAP NOTE
----  ---------------------------------------------------------------------------------------------------------------------------  ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
T-26  outcome expected blocked_override_available, got allowed; alert expected Medium, got None; rules expected ['P1-R1'], got []  Text is not read from images in this model, so the rule cannot match. Send image-only files to a manual review queue, and check whether your tenant has optical character recognition turned on.
T-27  outcome expected blocked_override_available, got allowed; alert expected Medium, got None; rules expected ['P1-R1'], got []  DLP cannot read inside an archive that is locked with a password, so the mail goes out. Block password protected attachments in a mail flow rule and tell users why.

25 pass, 0 fail, 2 known gap, 0 gap closed
```

Twenty-five cases pass and two are known gaps. T-26 is a scanned PDF with no text layer and T-27 is a password protected archive. The model cannot read either, so each case records the miss and the workaround. T-03, T-12 and T-14 are the other kind of limit: a valid card number, a national ID or a patient reference with no supporting words is allowed, because the rules need confidence 85 or 75. That is a decision, and the cases make it visible. A reader who disagrees changes the rule and the case together. T-05 and T-06 show the count edge: nine cards are held for a reason and ten are blocked outright.

The oversharing report, top ten sites of twenty:

```text
SCORE  TIER      SITE                      OWNER                    WHY                                                                                                FIRST ACTION
-----  --------  ------------------------  -----------------------  -------------------------------------------------------------------------------------------------  ---------------------------------------------------------
100    Critical  Customer Onboarding 2024  Customer Operations      14 Anyone links on a site with sensitive items; 29% of items are sensitive (+4 more)               Remove Anyone links and re-share to named people
100    Critical  Supplier Onboarding       Procurement              6 Anyone links on a site with sensitive items; 27% of items are sensitive (+2 more)                Remove Anyone links and re-share to named people
98     Critical  Legacy Projects 2019      (none)                   2 Anyone links on a site with sensitive items; open to Everyone except external users (+4 more)    Remove Anyone links and re-share to named people
91     Critical  Marketing Assets          Marketing Operations     220 Anyone links on a site with sensitive items; open to Everyone except external users (+3 more)  Remove Anyone links and re-share to named people
88     Critical  Legal Contracts           Legal Operations         1 Anyone link on a site with sensitive items; 33% of items are sensitive (+2 more)                 Remove Anyone links and re-share to named people
83     Critical  Sales Proposals           Sales Operations         18 Anyone links on a site with sensitive items; 15% of items are sensitive (+3 more)               Remove Anyone links and re-share to named people
73     Critical  Clinic Referrals          Clinical Administration  46% of items are sensitive; open to Everyone except external users (+2 more)                       Replace Everyone except external users with a named group
73     Critical  Old Merger Room           (none)                   46% of items are sensitive; 14 guests (+3 more)                                                    Run a guest access review and remove idle guests
63     High      Events 2025               Marketing Operations     40 Anyone links on a site with sensitive items; 10 company-wide links (+2 more)                    Remove Anyone links and re-share to named people
58     High      Project Atlas             Programme Office         3 Anyone links on a site with sensitive items; 4 company-wide links (+1 more)                      Remove Anyone links and re-share to named people
... 10 more sites, lower scores

20 sites, 8 Critical, 2 High, 4 Medium, 6 Low
309 Anyone links on 9 sites
10 sites hold sensitive items and are open to Anyone links or Everyone except external users
4 sites have had no activity for 180 days or more, 2 have no owner
```

Eight of the 20 sample sites score Critical, and all of them hold sensitive items and are open to Anyone links, Everyone except external users, or fourteen guests on a site with no owner. Two sites show how the scoring behaves on purpose. The intranet news site has five Anyone links and scores 0, because its label is Public and open sharing there is by design. The HR case files site holds 400 sensitive items and scores 0, because it is labelled and closed. A site is not risky for what it holds alone, but for what it holds and who can reach it.

Checking the tools: a Critical control that fails cannot be excused. With `auditLogIngestion` set to false and an exception added for OPS-01, the control stays FAIL and the record shows `INVALID  Critical controls cannot have an exception`. Running the same sample as of 2027-03-15 shows EX-001 as `ACTIVE  expires in 15 days`, and as of any date after 2027-03-30 the control returns to FAIL. Turning off the justification on the card override rule in a copy of the standard makes the design self-check fail with `DLP-05 FAIL: override without justification` and the validator reject the standard in `CHK-03`. Lowering the card rule confidence to 65 in a copy of the standard makes `T-03` fail, because a bare card number is then blocked. Changing one status in a copy of the expected file makes the validator print `CHK-08  sample results  FAIL`. Running the checker with `--fail-on High` exits with 1 on the sample, because High controls fail, and `oversharing_report.py --fail-on Critical` exits with 1 because Critical sites exist.

CHK-07 is the one worth knowing about. The validator builds an export from the standard itself and checks that it passes every control. A standard that fails its own controls is contradicting itself, and the validator says so before anyone deploys it.

On a real tenant, the scheme is working when each evidence line matches the Purview and SharePoint admin portals, the NOT CHECKED list is short and explained, every lab case passes or has a known gap with an owner, every EXCEPTION has a live owner and date, no policy has sat in test mode for more than 30 days, and the count of Critical and High sites falls from one month to the next.

## Folder contents

| Path | What it is |
|---|---|
| `config/dlp-standard.json` | Sensitive information types, DLP policies and rules, retention policies and labels, the oversharing model, 25 controls with framework references, fixes and scoring, and the exception policy |
| `data/dlp-export.sample.json` | Synthetic tenant export with deliberate weaknesses |
| `data/exception-register.sample.csv` | Four exceptions: active, expired, invalid and stale |
| `data/expected-results.json` | The statuses the checker must give on the sample data |
| `data/dlp-test-cases.sample.json` | 27 test cases with steps and expected results |
| `data/sharing-inventory.sample.csv` | Twenty synthetic sites with links, guests, labels and activity |
| `queries/Q-01` to `Q-05` | DLP matches, overrides, Anyone links, guest invites and external shares, policy changes |
| `searches/S-01` to `S-04` | Content search queries for eDiscovery |
| `scripts/export-dlp-config.ps1` | Read-only collector. Not run |
| `scripts/publish-dlp.ps1` | Preview-first build script for policies, retention and sharing settings. Not run |
| `scripts/check_dlp.py` | Scores an export and applies the exception register |
| `scripts/dlp_tests.py` | Runs the test cases against the standard and writes the lab sheet |
| `scripts/oversharing_report.py` | Ranks sites by oversharing risk and names the first action |
| `scripts/validate_dlp.py` | Keeps the standard, scripts, queries, sample data, test cases and README in step |
| `scripts/make_sample_data.py` | Regenerates the synthetic files and builds the ideal export |
| `scripts/run-sample-checks.sh` | Runs everything on the sample data |
| `runbooks/` | Find the data, build and simulate, enforce by ring, reduce oversharing, investigate sharing, exceptions and monthly review |
| `templates/` | Exception request, site owner review, investigation case note, rule change request, user notice, monthly review and the generated lab test sheet |
| `docs/dlp-notes.md` | Gotchas: test mode, policy delay, old files, confidence, counts, Teams guests, images, override, retention deletes, holds, Anyone links, Content Explorer access, and the example sensitive information types |

## Design decisions

| Decision | Reason |
|---|---|
| One standard file feeds the checker, the build script, the test runner, the oversharing report and the validator | Settings written in five places drift apart. The validator fails when they disagree. |
| New policies start in test mode, and test mode expires in the score after 30 days | Test mode shows what a rule would do with no harm. A policy left there looks like cover and protects nobody, so DLP-02 makes it visible. |
| Block with override and a written reason for cards and accounts, no override for patient data and top labels | A reason is evidence and slows the careless send. Patient data and top labels have an owner and a clear rule, so there is nothing to argue in the moment. |
| Rules need supporting words, not just a pattern | A bare number is mostly noise, and noise teaches users to ignore blocks. T-03, T-12 and T-14 show the price: some real data is missed. |
| Ten cards is a block with no override, nine is not | A batch of numbers is a different event from one number typed by mistake. The cases T-05 and T-06 pin the edge. |
| Inside traffic gets a tip, not a block | Staff need to work. A tip teaches without stopping the job, and the audit log still shows it. |
| Retention policies that delete are created disabled | A deleted chat is gone. The person turning it on should do it on purpose, after testing one team. |
| Record labels that delete go through a disposition review | Records should not vanish on a timer. A named person confirms nothing is on hold or still needed. |
| Nothing deletes sooner than 365 days | Short windows destroy the evidence an investigation needs. A year is the floor. |
| The oversharing score weighs exposure, then sensitivity | A sensitive site that is closed is fine, and an open site with no sensitive data is a smaller problem. The two together are the cleanup list. |
| Sites labelled Public are not scored for open sharing | They are open on purpose. Scoring them would bury the real cases. |
| The tier weights and actions live in the standard | The ranking is a decision. One file, one review, one history. |
| Tenant sharing settings run only when named, and SHR-01 says what breaks | Turning off Anyone links stops links that already exist. People should see the count first and choose. |
| NOT CHECKED is outside the score | A setting the collector could not read must never look like a pass or hide a real weakness. |
| An exception still counts as open risk, expires by itself, lasts 180 days at most and cannot cover Critical controls | The score then falls only when settings are fixed, not when paperwork is filed. A permanent exception is just a different standard. |
| The test runner is a model, and the same cases make a lab sheet | The model checks that the standard says what the business signed off. Only the lab shows what the tenant does, so both use the same cases. |
| A known gap is recorded in the case, not hidden | The scanned PDF and the locked archive show real limits and an owner for the workaround. |
| Evidence is text with a setting name and a value | Text can be diffed, stored and checked. Screenshots go stale and often show names. |

## Checklist

- [ ] The data types are agreed, tested in a lab and written in a private copy with the real formats
- [ ] The test cases were extended with the files your people really handle, using synthetic data only
- [ ] The policies were built in a lab tenant first and every lab sheet case passed or has a known gap with an owner
- [ ] The collector output matches the shape of the sample export and every FAIL was confirmed in the Purview and SharePoint portals
- [ ] Every policy ran in test mode long enough to read its matches, and the rules were tuned before enforcement
- [ ] The alert address is a monitored mailbox and DLP alerts reach the workspace
- [ ] Each ring got the user notice a week before and stayed a week without open tickets
- [ ] The retention periods were agreed with legal and records owners, and the reviewers for record labels are named
- [ ] Delete policies were tried on one team or site before they were enabled everywhere
- [ ] The sharing inventory was built from real reports and every Critical and High site has an owner and a date
- [ ] The Anyone link count and the people who create them were read before SHR-01 was applied
- [ ] The Content Explorer and eDiscovery role groups are small and reviewed
- [ ] Every exception has an owner, an approver, a compensating control and an end date within 180 days
- [ ] The exports, the register, the inventory and the case notes are stored outside any public repository
- [ ] The monthly review is scheduled and a regression raises a ticket

## Going further

- Build the label scale that rule group DLP-P4 reads in project 27, so a label also drives what may leave.
- Use project 29 to test what an assistant may surface from the sites this report ranks, and to apply labels and clean up before an assistant is allowed to read them.
- Add the restricted label for protected health information, custom types for medical record numbers and the device rules in project 30.
- Add the sharing, guest and audit controls from project 26 into the same monthly report, so one score covers DLP and the tenant baseline around them.
- Add Conditional Access for unmanaged devices from projects 17 and 18, so a block on download or sync is enforced at sign-in.
- Send the override and Anyone link queries to Sentinel as analytics rules with the detections from projects 24 and 34, so a burst of overrides raises an incident.
- Use project 38 to turn a confirmed leak into a full incident, and project 37 to turn the checker output, the register and the case notes into an audit evidence pack.

Related lab [B02 Payment data protection](../../labs#b02)

Related lab [L01 eDiscovery and legal hold](../../labs#l01)

Related lab [L04 Defensible records disposal](../../labs#l04)

Related lab [D02 Privacy rights intake](../../labs#d02)

Related lab [D04 Insider risk review](../../labs#d04)
