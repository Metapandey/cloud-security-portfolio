# 27. Classification and sensitivity labels

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 27: Classification and sensitivity labels. One label scale with a standard, a publishing scope per group, an exception register that expires, user guidance and test cases that run before any user sees a label" width="100%"></p>

A kit for giving a Microsoft 365 tenant one scale of sensitivity labels, a standard that says what each label means and does, a publishing scope that puts labels in front of people ring by ring, an exception register that expires, a one page user guide and test cases that run before any user sees a label. It holds a label standard of 28 controls and an 8 label taxonomy, a read-only collector, a checker that scores a tenant export and applies the exception register, a preview-first script that builds and publishes the labels, 31 test cases that run as a model and as a lab sheet, four KQL queries, five runbooks, five templates and a note on gotchas.

All names, IDs and data in this folder are placeholders or synthetic. Nothing here comes from a real customer, and the tenant is a made-up `contoso.example` with an all-zero tenant ID. The card numbers in the test cases are well-known test numbers and every other identifier is invented. Terraform and Bicep are not used, because sensitivity labels are Microsoft Purview tenant settings and not Azure resources. The Python tools were run on the sample data and their real output is in the Verify section, the JSON files were parsed, the Python files passed `py_compile` and the shell script passed `bash -n`. The checker, the test runner and the validator were also run against modified copies, and they failed as they should. The PowerShell scripts are parsed and linted in this repository's GitHub Actions, but have not been run against a live tenant. They follow the cmdlet documentation, so expect to fix names in a lab. The KQL was not run against a workspace. The test runner is a model of the standard and not of Microsoft Purview, so only the lab sheet shows what a tenant does. Check these in a lab before you trust them: the policy `Settings` keys and the `AttachmentAction` advanced setting, the shape of the `LabelActions` strings that the collector parses, the `Type` value of a policy location, the format of `EncryptionRightsDefinitions` when it names a domain, the container sharing and unmanaged device properties, the AIPService super user cmdlets, how auto-labeling treats an existing label, and the audit `ActionType` and `SensitivityLabelEventData` names in the queries. Test in a lab tenant before you run anything against a customer.

## Overview

Most tenants that have sensitivity labels have too many of them, or labels nobody can explain, or labels that exist and are published to nobody. Users do not know which to choose, so they pick the first one or the default. Auditors ask what Confidential means and get three answers. Meanwhile the content that really needs care sits unlabelled in a team site.

A label scheme only works if it is small, if each label has one meaning and one handling rule, and if the rollout is slow enough to catch mistakes. This project gives that scheme a fixed shape. The standard holds a taxonomy of four tiers (Public, General, Confidential, Highly Confidential), the sublabels under the top two, the protection each label applies (marking, encryption, container settings), three publishing policies with their groups, four example sensitive information types, four auto-labeling rules and the sharing limits per tier. On top of that sit 28 controls in six areas: taxonomy, publishing and user policy, protection and marking, Teams, groups and sites, auto-labeling, and audit and operations. Each control names the setting, the rule, ISO 27001, SOC 2 and HIPAA references, the fix and whether it is safe to apply at once or needs a staged rollout.

| Tier | Label | Protection | Handling rule in one line |
|---|---|---|---|
| 0 | Public | None | Share freely |
| 1 | General (default) | None | Colleagues and named outside people. No Anyone links |
| 2 | Confidential, All Employees | Footer. Private team or site, limited on unmanaged devices | Employees only |
| 2 | Confidential, Partners | Footer. Encrypted for the company and one agreed partner domain | Employees and the named partner |
| 3 | Highly Confidential, All Employees | Header, footer, watermark. Encrypted. Guests and external sharing blocked | Employees only, not on unmanaged devices |
| 3 | Highly Confidential, Named Recipients | Header, footer, watermark. Encrypted with permissions chosen at apply time | Only the people named |

Two tools make the standard testable. The checker reads one export of a tenant and gives each control PASS, FAIL, EXCEPTION or NOT CHECKED. A control with no data is NOT CHECKED and left out of the score, so a collection gap never looks like a pass. The exception register is where the business argues for a setting it needs, and a record is valid only with an owner, an approver, a compensating control and an end date within 180 days. The test runner takes 31 cases such as "a card number with the word visa lands on Highly Confidential" and "a contractor cannot pick a label that was not published to them", and runs them against the standard. The same cases are written out as a lab sheet, so a person can repeat them with a test user in a real tenant.

### At a glance

| | |
|---|---|
| **Scenario** | A tenant has labels that were set up once and never agreed. There are too many, nobody can say what they mean, some are not published, and the files that need care are not labelled. The business wants labels that people use, and a way to show an auditor what each one does. |
| **Use it when** | You need one agreed label scale with a standard behind it, a safe order to publish it, a way to prove it behaves as promised before users see it, and a record of every deliberate exception. |
| **Look elsewhere when** | You want DLP rules, retention and clean-up of oversharing (projects 28 and 29). You want a Copilot rollout with protected health information (project 30). You want to set sharing, guest and audit settings for the tenant (project 26). You want Conditional Access for unmanaged devices (projects 17 and 18). You want device settings (project 32). You want an audit evidence pack (project 37). |
| **You get** | `config/label-standard.json` with a taxonomy, three publishing policies, four auto-labeling rules and 28 controls, a read-only collector, a checker with an exception register, a preview-first build and publish script, a test runner with 31 cases that also writes a lab sheet, a consistency validator, a synthetic tenant export and register, four KQL queries, five runbooks, five templates and a note on gotchas. |
| **Main tools** | Microsoft Purview sensitivity labels and auto-labeling, Security and Compliance PowerShell, Microsoft Graph, KQL for Microsoft Sentinel and Defender XDR, Python 3 (standard library only), Bash |
| **Effort** | An hour to run the sample checks and read the standard. A day to build and test the labels in a lab tenant. Three to six weeks to roll out a mid-size tenant, most of it spent on the working session, the pilot ring and user guidance rather than on commands. After that, an hour a month for the review. |

## Where it is used

- Banking, finance and legal teams that need to show an auditor how contracts, customer records and card data are marked, who can open them and who approved each exception
- Healthcare organisations that must mark and protect patient information before they turn on tools such as Copilot, with the label scale agreed first
- Hospitality, manufacturing and education organisations that share with many partners and suppliers and need a label that opens only for one named partner domain
- Managed service providers that want one starting scale for every customer tenant, with the exceptions recorded per customer

## My work on this

This folder is a generic rebuild. The real work covered:

- I designed the classification taxonomy and wrote the label standard
- I set the publishing scope, so labels reached people by group and in steps
- I handled exceptions to the standard
- I wrote user guidance for the labels
- I tested the labels before rollout

Not in this folder: any customer taxonomy, label name, policy, group, domain, sensitive information type, test file, user guide, report or export, and any screenshots. The label scale, controls, thresholds, sensitive data patterns and test cases here are a generic reconstruction, and every name and number in the sample data is an example.

## What it builds

- `config/label-standard.json`, the standard: the taxonomy of 8 labels with tooltip, description, handling rule, marking, encryption and container settings, three publishing policies, four sensitive information types, four auto-labeling rules, the sharing limits per tier and 28 controls with the rule, reason, ISO 27001 / SOC 2 / HIPAA references, fix, scripted or manual, rollout type, owner and effort
- `scripts/export-label-config.ps1`, a read-only collector for labels, label policies, auto-labeling policies and tenant settings that writes the export (not run)
- `scripts/check_labels.py`, which scores an export, applies the exception register and writes a text table, JSON and a Markdown report
- `scripts/label_tests.py`, which runs the test cases against the standard and writes the lab sheet
- `scripts/publish-labels.ps1`, which builds the labels, publishes one policy to one group, creates auto-labeling policies in simulation and sets three tenant settings, and runs only with `-Apply` (not run)
- `scripts/validate_labels.py`, which fails when the standard, collector, build script, queries, sample data, test cases and README disagree
- `scripts/make_sample_data.py`, which regenerates the synthetic export and the exception register, and builds the ideal export the validator uses
- `data/`, a made-up tenant with deliberate weaknesses, a four-row exception register, the statuses the checker must give and 31 test cases
- `queries/Q-01` to `Q-04`, KQL for lowered or removed labels, label adoption per day, people who lower labels most often and changes to labels and policies
- Five runbooks, five templates, a lab test sheet and `docs/label-notes.md`

## Architecture

[![Label export and Publication standard feed Check label policy. Output and review paths show Coverage score and Publication gap.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 27` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Confirm behavior in the relevant Office clients before enforcement.

### Reference design


```mermaid
flowchart LR
    STD[label-standard.json: taxonomy, policies, rules, controls] --> PUB[publish-labels.ps1: preview, then -Apply]
    PUB --> LAB[Labels in Purview, unpublished]
    LAB --> POL[Label policy per ring and group]
    POL --> USERS[People in Office, Outlook, Teams and SharePoint]
    PUB --> AUTO[Auto-labeling in simulation, then enforced]
    AUTO --> USERS
    TEN[Tenant, read access] -->|export-label-config.ps1| EXP[labels-export.json]
    EXP --> CHK[check_labels.py]
    STD --> CHK
    REG[exception-register.csv] --> CHK
    CHK --> REP[Score by area, open findings, register health]
    STD --> TST[label_tests.py: 31 cases]
    TST --> SHEET[Lab sheet for a test user]
    LOGS[CloudAppEvents, OfficeActivity] -->|Q-01 to Q-04| REP
    STD -->|validate_labels.py| OK[Standard, scripts, queries and samples agree]
```

## Life of one file

```mermaid
flowchart TD
    A[File created] --> B[Default label General applied]
    B --> C{User picks another label?}
    C -->|yes| D[Label recorded in the audit log]
    C -->|no| E[Stays General]
    D --> F
    E --> F[Auto-labeling scans the file]
    F --> G{An enforcing rule matches at its confidence and count?}
    G -->|no| H[Label unchanged, miss possible for images]
    G -->|yes| I{Rule label higher than the current one?}
    I -->|yes| J[Label raised, encryption and marking follow]
    I -->|no| K[Current label kept, never lowered]
    J --> L
    H --> L
    K --> L{User tries to lower the label?}
    L -->|yes| M{Reason typed?}
    M -->|no| N[Blocked until a reason is given]
    M -->|yes| O[Lowered and logged, seen in Q-01 and Q-03]
    L -->|no| P[Label stays]
```

## Use

Run the checks on the sample data first. They need only Python 3:

```bash
./scripts/run-sample-checks.sh
```

That runs the commands below:

```bash
python3 scripts/validate_labels.py config/label-standard.json
python3 scripts/check_labels.py config/label-standard.json data/labels-export.sample.json --exceptions data/exception-register.sample.csv --as-of 2026-12-14
python3 scripts/label_tests.py config/label-standard.json data/label-test-cases.sample.json
```

The sample tenant is made up. It has the eight labels of the standard plus one old label that was never retired, a default label and a downgrade reason that are set, mandatory labeling that is off, a Partners label with no tooltip, encryption that allows 90 days offline, a Confidential label with no footer, a Confidential team template that opens fully on personal laptops, a contractor policy scoped to two single users with no help link, and auto-labeling policies that are stuck in simulation, too loose or limited to mail. It gives a mix of results: passes for the taxonomy order, the default label, encryption on Highly Confidential and the audit log, failures for publishing, footers, offline access and auto-labeling, one active exception, one expired exception, one invalid exception and one stale exception.

### Run it on a lab tenant

Production values are the default, and nothing is written until you ask. The build script prints the command for each label and policy and changes the tenant only with `-Apply`. Labels are created but not published, so nobody sees them. A policy is created only when you pass `-Publish` and `-PolicyGroup`, and then only for that group. Auto-labeling policies start in simulation, which changes no file. With `-Apply` the script refuses to run until you pass `-OrgDomain` and `-PartnerDomain` to replace the example domains in the encryption rights.

```powershell
./scripts/publish-labels.ps1 -OrgDomain contoso-lab.example -PartnerDomain fabrikam-lab.example                              # preview the labels
./scripts/publish-labels.ps1 -OrgDomain contoso-lab.example -PartnerDomain fabrikam-lab.example -Apply                       # create them, unpublished
./scripts/publish-labels.ps1 -OrgDomain contoso-lab.example -PartnerDomain fabrikam-lab.example -UpdateExisting              # preview changes to labels that exist
./scripts/publish-labels.ps1 -Publish Pilot -PolicyGroup labels-lab@contoso-lab.example -Apply                        # publish to a lab group
./scripts/publish-labels.ps1 -AutoLabel -Apply                                                                # auto-labeling in simulation
./scripts/publish-labels.ps1 -TenantControls PRO-06,OPS-01 -Apply                                             # two tenant settings
```

Create the custom sensitive information types first (patterns are in `docs/label-notes.md`), or the script skips the rules that use them and says so. Then collect and check the tenant. The collector only reads, and the export holds real group and domain names, so keep it out of repositories.

```powershell
./scripts/export-label-config.ps1 -TenantName contoso -OutFile labels-export.json
```

```bash
python3 scripts/check_labels.py config/label-standard.json labels-export.json --markdown report.md
```

Pass `-LabelActivityToWorkspace` to the collector only if you have confirmed the Microsoft Purview Information Protection connector in Sentinel, otherwise OPS-02 is NOT CHECKED.

### Run the lab sheet

The test runner is a model. To see what the tenant does, write the sheet and run every case by hand with a test user.

```bash
python3 scripts/label_tests.py config/label-standard.json data/label-test-cases.sample.json --sheet templates/lab-test-sheet.md
```

### Run the evidence queries

Run each file in `queries/` in the workspace that holds the audit data, and save the output with the date. Run `queries/Q-02-label-adoption-by-day.kql` weekly during the rollout, and `queries/Q-01-label-downgrades-and-removals.kql` before you decide whether the downgrade reason is working.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 27: Agree the taxonomy, Build and test in a lab, Publish to the pilot ring, Switch on in steps, Record exceptions, Review monthly" width="100%"></p>

#### Step 1. Agree the taxonomy

Run the working session in `runbooks/01-agree-the-taxonomy.md` with security, compliance, legal and two or three business teams. Settle the labels, the handling rule for each and who owns the scale.

```bash
python3 scripts/validate_labels.py config/label-standard.json
```

**Done when:** the standard is signed off, every label has an owner and a handling rule, and the pilot group is named.

#### Step 2. Build and test in a lab

Run the test cases against the standard, create the labels in a lab tenant (they stay unpublished), then run the same cases by hand. Follow `runbooks/02-build-and-test.md`.

```bash
python3 scripts/label_tests.py config/label-standard.json data/label-test-cases.sample.json
python3 scripts/label_tests.py config/label-standard.json data/label-test-cases.sample.json --sheet templates/lab-test-sheet.md
```

```powershell
./scripts/publish-labels.ps1 -OrgDomain contoso-lab.example -PartnerDomain fabrikam-lab.example          # preview
./scripts/publish-labels.ps1 -OrgDomain contoso-lab.example -PartnerDomain fabrikam-lab.example -Apply   # create labels
```

**Done when:** every case passes in the lab, or has a known gap note with an owner.

#### Step 3. Publish to the pilot ring

Publish the policy to the pilot group only. Send `templates/user-notice.md` and `templates/user-guide.md` first. Follow `runbooks/03-publish-by-ring.md`.

```powershell
./scripts/publish-labels.ps1 -Publish Pilot -PolicyGroup labels-pilot@contoso-lab.example -Apply
```

**Done when:** the pilot ring had no open label tickets for a week.

#### Step 4. Switch on in steps

Turn on the default label, then the downgrade reason, then mandatory labeling, then auto-labeling in simulation. Enforce an auto-labeling policy only after you have read its simulation matches.

```powershell
./scripts/publish-labels.ps1 -AutoLabel -Apply                   # simulation
./scripts/publish-labels.ps1 -AutoLabel -EnforceAutoLabel -Apply # after review
```

**Done when:** the checker shows no High FAIL and the unlabelled share is below the agreed target.

#### Step 5. Record exceptions

Anything the business must keep goes in the register, using `templates/exception-request.md` and `runbooks/04-handle-exceptions.md`.

```bash
python3 scripts/check_labels.py config/label-standard.json labels-export.json --exceptions exception-register.csv --fail-on High
```

**Done when:** every FAIL on a needed setting is an ACTIVE exception with an owner and a date, or has a dated fix.

#### Step 6. Review monthly

Collect the tenant, check it, run the four queries and re-run the test cases. Follow `runbooks/05-monthly-review.md`.

```powershell
./scripts/export-label-config.ps1 -TenantName contoso -OutFile labels-export.json
```

**Done when:** every regression has an owner and an outcome, and the report is stored.

<!-- rollout:end -->

## Verify

Run the checks on the sample data. These are the real outputs.

The consistency checker:

```text
CHECK   TARGET                RESULT  DETAIL
------  --------------------  ------  ----------------------------------------------
CHK-01  28 controls           PASS    all controls complete
CHK-02  6 areas               PASS    IDs unique and every check is used
CHK-03  8 labels, 3 policies  PASS    taxonomy, policies and rules agree
CHK-04  collector and sample  PASS    every exported property is collected
CHK-05  publish-labels.ps1    PASS    3 tenant, 18 from the standard, 7 manual
CHK-06  4 query ids           PASS    all named queries exist
CHK-07  design self-check     PASS    the standard passes all 28 of its own controls
CHK-08  sample results        PASS    28 statuses match the expected file
CHK-09  exception policy      PASS    9 required fields, max 180 days
CHK-10  31 test cases         PASS    30 pass, 1 known gap
CHK-11  README paths          PASS    every path in the README exists
CHK-12  long dashes           PASS    none found

12 passed, 0 failed
```

The label check, with the exception register applied as of 2026-12-14:

```text
Contoso (synthetic), collected 2026-12-14T09:00:00Z, checked as of 2026-12-14

CONTROL  SEVERITY  STATUS       TITLE
-------  --------  -----------  -------------------------------------------------------------------------
TAX-01   Medium    PASS         No more than 5 top-level labels
TAX-02   Low       PASS         No parent label has more than 4 sublabels
TAX-03   High      PASS         Label order rises with sensitivity and priorities are unique
TAX-04   Medium    FAIL         Every label has a tooltip and an admin description
TAX-05   Medium    FAIL         No label exists outside the standard
TAX-06   Medium    PASS         Every label in the standard exists in the tenant
POL-01   Medium    FAIL         Every label is published to someone
POL-02   High      PASS         The all-staff policy sets General as the default label
POL-03   High      EXCEPTION    Labeling is mandatory in the all-staff policy
POL-04   Medium    PASS         Lowering a label needs a written justification
POL-05   Medium    FAIL         Email takes the highest label of its attachments
POL-06   Low       FAIL         Policies are scoped to groups and not to single users
PRO-01   High      PASS         Every Highly Confidential label applies encryption
PRO-02   Medium    FAIL         Encrypted labels allow offline use for 30 days or less
PRO-03   High      PASS         No label grants rights to any authenticated user
PRO-04   Medium    FAIL         Labels at Confidential and above show a footer
PRO-05   High      PASS         The super user feature is on and has a recovery group
PRO-06   High      PASS         Labels work on Office files in SharePoint and OneDrive
CON-01   High      PASS         Labels can be applied to Teams, groups and sites
CON-02   High      PASS         The most sensitive container label blocks guests and external sharing
CON-03   Medium    FAIL         Confidential and above containers are private and limit unmanaged devices
AUT-01   High      FAIL         Each required type of sensitive data has an auto-labeling policy
AUT-02   Medium    FAIL         No auto-labeling policy stays in simulation for more than 30 days
AUT-03   Medium    FAIL         Enforcing policies need medium or higher confidence
AUT-04   Medium    FAIL         Enforcing policies cover Exchange, SharePoint and OneDrive
OPS-01   Critical  PASS         Unified audit log ingestion is on
OPS-02   Medium    NOT CHECKED  Label activity reaches a Log Analytics workspace
OPS-03   Low       FAIL         Every policy links to the user guide

AREA  NAME                        SCORE
----  --------------------------  -----
TAX   Taxonomy                    66.7
POL   Publishing and user policy  38.5
PRO   Protection and marking      75.0
CON   Teams, groups and sites     75.0
AUT   Auto-labeling               0.0
OPS   Audit and operations        83.3

CONTROL  EXCEPTION NOTE
-------  -----------------------------------------------------
TAX-02   stale exception EX-003: the control passes, remove it
POL-03   EX-001 until 2027-03-30, owner Finance Systems
PRO-02   EX-002 does not apply: expired on 2026-09-30
CON-03   EX-004 does not apply: owner is empty

EXCEPTION  CONTROL  STATE    DETAIL
---------  -------  -------  ----------------------------------------
EX-001     POL-03   ACTIVE   ok
EX-002     PRO-02   EXPIRED  expired on 2026-09-30
EX-003     TAX-02   STALE    the control passes, remove the exception
EX-004     CON-03   INVALID  owner is empty

13 pass, 13 fail, 1 exception, 1 not checked
label standard score 56.2 (Fair)
```

Thirteen controls pass, thirteen fail, one is covered by an exception and one is not checked, which gives a score of 56.2 and a rating of Fair. The sample was built so each result can be traced. POL-03 is an EXCEPTION because EX-001 is complete, within 180 days and unexpired. PRO-02 fails because EX-002 ended on 2026-09-30. CON-03 fails because EX-004 has no owner. TAX-02 passes, so EX-003 is flagged as stale. OPS-02 is NOT CHECKED because the export has no value for the workspace setting, and it is left out of the score. The score counts only PASS, so an exception is open risk until the setting is fixed. The old label breaks two controls at once: TAX-05, because it is outside the standard, and POL-01, because it is in no policy.

The test cases, run against the standard:

```text
CASE  STATUS     ACTION           LABEL / OUTCOME                                           TITLE
----  ---------  ---------------  --------------------------------------------------------  ----------------------------------------------------------------
T-01  PASS       create           General / labelled                                        New document by an employee
T-02  PASS       create           General / labelled                                        New document by a pilot user
T-03  PASS       create           - / unlabelled                                            New document by someone who has no label policy
T-04  PASS       edit_unlabelled  - / prompt_for_label                                      Employee saves an old unlabelled file
T-05  PASS       scan             HighlyConfidential-AllEmployees / labelled                Payment card number with a supporting word
T-06  PASS       scan             - / no_match                                              Sixteen digits that fail the card checksum
T-07  PASS       scan             Confidential-AllEmployees / labelled                      Three customer account numbers with supporting words
T-08  PASS       scan             - / no_match                                              Two customer account numbers are below the count
T-09  PASS       scan             - / no_match                                              Six employee IDs with no supporting words
T-10  PASS       scan             Confidential-AllEmployees / labelled                      Five employee IDs in a payroll file
T-11  PASS       scan             HighlyConfidential-AllEmployees / labelled                Card data raises a Public label
T-12  PASS       scan             HighlyConfidential-AllEmployees / kept_existing           Auto-labeling never lowers an existing label
T-13  PASS       scan             HighlyConfidential-AllEmployees / labelled                Two matches, the higher label wins
T-14  PASS       downgrade        HighlyConfidential-AllEmployees / justification_required  Lowering a label without a reason
T-15  PASS       downgrade        General / allowed_logged                                  Lowering a label with a reason
T-16  PASS       downgrade        Confidential-AllEmployees / allowed                       Raising a label needs no reason
T-17  PASS       downgrade        General / label_not_available                             A contractor cannot choose a label that is not published to them
T-18  PASS       downgrade        General / label_not_applicable                            A parent label cannot be applied on its own
T-19  PASS       attach_email     HighlyConfidential-AllEmployees / inherited               Email with a Highly Confidential attachment
T-20  PASS       attach_email     HighlyConfidential-AllEmployees / kept                    A higher email label is kept
T-21  PASS       share            HighlyConfidential-AllEmployees / block                   Anyone link on a Highly Confidential file
T-22  PASS       share            General / block                                           Anyone link on a General file
T-23  PASS       share            Confidential-Partners / allow                             Partners file shared with the agreed partner domain
T-24  PASS       share            Confidential-Partners / block                             Partners file shared with another domain
T-25  PASS       share            Confidential-AllEmployees / block                         All Employees file shared with a guest
T-26  PASS       share            Confidential-AllEmployees / web_only                      Confidential file on an unmanaged device
T-27  PASS       share            HighlyConfidential-AllEmployees / block                   Highly Confidential file on an unmanaged device
T-28  PASS       share            HighlyConfidential-NamedRecipients / allow                Named Recipients file sent to a named person
T-29  PASS       share            HighlyConfidential-NamedRecipients / block                Named Recipients file opened by someone who was not named
T-30  PASS       scan             - / no_match                                              Valid card number with no supporting words
T-31  KNOWN GAP  scan             - / no_match                                              Scanned PDF with a card number and no text layer

CASE  DETAIL                                                                                             KNOWN GAP NOTE
----  -------------------------------------------------------------------------------------------------  ---------------------------------------------------------------------------------------------------------------------
T-31  label expected HighlyConfidential-AllEmployees, got None; outcome expected labelled, got no_match  Text is not read from images in this model, so the rule cannot match. Send image-only files to a manual review queue.

30 pass, 0 fail, 1 known gap, 0 gap closed
```

Thirty cases pass and one is a known gap. T-31 is a scanned PDF with no text layer, which the model cannot read, so the case records the miss and the advice to send image-only files to a manual review queue. T-30 is the reverse: a valid card number with no supporting words is not labelled, because AL-01 needs confidence 85. That is a decision, and the case makes it visible. A reader who disagrees changes the rule and the case together.

Checking the tools: a Critical control that fails cannot be excused. With `auditLogIngestion` set to false and an exception added for OPS-01, the control stays FAIL and the record shows `INVALID  Critical controls cannot have an exception`. Running the same sample as of 2027-03-15 shows EX-001 as `ACTIVE  expires in 15 days`, and as of any date after 2027-03-30 the control returns to FAIL. Switching off the downgrade reason in a copy of the standard makes the test runner print `T-14  FAIL` and `T-15  FAIL` and exit with 1, and the validator print `CHK-07  design self-check  FAIL  POL-04 FAIL: downgrade justification is off in: Contoso-Labels-AllStaff` and a failed `CHK-10`. Lowering the AL-01 confidence to 65 in a copy of the standard makes `T-30` fail. Changing one status in a copy of the expected file makes the validator print `CHK-08  sample results  FAIL  TAX-05 FAIL != PASS`. Running the checker with `--fail-on High` exits with 1 on the sample, because High controls fail.

CHK-07 is the one worth knowing about. The validator builds an export from the standard itself and checks that it passes every control. A standard that fails its own controls is contradicting itself, and the validator says so before anyone deploys it.

On a real tenant, the scheme is working when each evidence line matches the Purview portal, the NOT CHECKED list is short and explained, every lab case passes or has a known gap with an owner, every EXCEPTION has a live owner and date, and the weekly adoption query shows more than the default label in use.

## Folder contents

| Path | What it is |
|---|---|
| `config/label-standard.json` | Taxonomy, publishing policies, sensitive information types, auto-labeling rules, sharing limits, 28 controls with framework references, fixes and scoring, and the exception policy |
| `data/labels-export.sample.json` | Synthetic tenant export with deliberate weaknesses |
| `data/exception-register.sample.csv` | Four exceptions: active, expired, invalid and stale |
| `data/expected-results.json` | The statuses the checker must give on the sample data |
| `data/label-test-cases.sample.json` | 31 test cases with steps and expected results |
| `queries/Q-01` to `Q-04` | Lowered or removed labels, adoption per day, repeat downgraders, label and policy changes |
| `scripts/export-label-config.ps1` | Read-only collector. Not run |
| `scripts/publish-labels.ps1` | Preview-first build, update, publish and auto-labeling script. Not run against a tenant |
| `scripts/check_labels.py` | Scores an export and applies the exception register |
| `scripts/label_tests.py` | Runs the test cases against the standard and writes the lab sheet |
| `scripts/validate_labels.py` | Keeps the standard, scripts, queries, sample data, test cases and README in step |
| `scripts/make_sample_data.py` | Regenerates the synthetic files and builds the ideal export |
| `scripts/run-sample-checks.sh` | Runs everything on the sample data |
| `runbooks/` | Agree the taxonomy, build and test, publish by ring, handle exceptions, monthly review |
| `templates/` | User guide, exception request, label change request, user notice, monthly review and the generated lab test sheet |
| `docs/label-notes.md` | Gotchas: parent labels, priority order, policy delay, defaults, encryption prerequisites, deleting labels, containers, images, and the example sensitive information types |

## Design decisions

| Decision | Reason |
|---|---|
| One standard file feeds the checker, the build script, the test runner and the validator | Settings written in four places drift apart. The validator fails when they disagree. |
| Four tiers, with sublabels only for the top two | People remember four. Sublabels carry the real differences, such as who may open a file, and the parent cannot be applied by mistake. |
| General is the default, not a higher label | A default that blocks work makes users fight the tool. A default of nothing leaves new files unlabelled. |
| Mandatory labeling goes on late | It is the step users notice most. By then they know the labels and the default has proved itself. |
| Labels are created unpublished, and a policy goes to one group | A label in no policy is invisible, so a lab build cannot affect users. The group is the ring. |
| Auto-labeling starts in simulation and only raises a label | Simulation changes no file and shows the matches. Never lowering a label means a pattern cannot undo a person's careful choice. |
| Matches need supporting words, not just a pattern | A bare number is mostly noise, and noise labelled Confidential teaches users to ignore labels. T-30 shows the price: some real data is missed. |
| Tier 3 labels encrypt, tier 2 labels mark | Marking tells a reader how to handle a page. Only encryption stops a copy from leaving. Encrypting everything would break co-authoring and partner work. |
| Encrypted labels allow 30 days offline at most | Long offline use means access after a leaver or a revoked share still works. |
| Lowering a label needs a written reason | A reason is evidence, and it slows the careless downgrade. Q-01 and Q-03 turn the reasons into a review. |
| NOT CHECKED is outside the score | A setting the collector could not read must never look like a pass or hide a real weakness. |
| An exception still counts as open risk, expires by itself, lasts 180 days at most and cannot cover Critical controls | The score then falls only when settings are fixed, not when paperwork is filed. A permanent exception is just a different standard. |
| The test runner is a model, and the same cases make a lab sheet | The model checks that the standard says what the business signed off. Only the lab shows what the tenant does, so both use the same cases. |
| A known gap is recorded in the case, not hidden | The scanned PDF case shows a real limit and an owner for the workaround. |
| The build script refuses example domains with `-Apply` | A lab run cannot encrypt a file for a domain that is not yours. |
| Evidence is text with a setting name and a value | Text can be diffed, stored and checked. Screenshots go stale and often show names. |

## Checklist

- [ ] The taxonomy is signed off, every label has an owner, a tooltip and a handling rule, and the exception approver and pilot group are named
- [ ] The test cases were extended with the files your people really handle, using synthetic data only
- [ ] The labels were built in a lab tenant first and every lab sheet case passed or has a known gap with an owner
- [ ] The collector output matches the shape of the sample export and every FAIL was confirmed in the Purview portal
- [ ] The custom sensitive information types exist and were tested on sample files
- [ ] The super user recovery group exists and is audited before any label encrypts
- [ ] Labels for Office files in SharePoint and OneDrive are on before encrypted labels are published
- [ ] Each ring got the notice and the user guide a week before, and stayed a week without open tickets
- [ ] Mandatory labeling and auto-labeling enforcement went on last, after the simulation matches were read
- [ ] Every exception has an owner, an approver, a compensating control and an end date within 180 days
- [ ] The exports, the register and the lab sheet results are stored outside any public repository
- [ ] The monthly review is scheduled and a regression raises a ticket

## Going further

- Add retention labels and the DLP rules that read these labels in project 28, so a label also drives what may leave and how long it is kept.
- Use project 29 to find the files that are shared too widely and label them, before any assistant is allowed to read them.
- Extend the label set with a restricted label for protected health information and custom types for medical record numbers in project 30.
- Add the sharing, guest and audit controls from project 26 into the same monthly report, so one score covers labels and the tenant baseline around them.
- Add Conditional Access for unmanaged devices from projects 17 and 18, so the `web_only` and `block` outcomes in the sharing rules are enforced at sign-in.
- Send the label activity queries to Sentinel as analytics rules with the detections from projects 24 and 34, so a burst of downgrades raises an incident.
- Use project 37 to turn the checker output, the register and the lab sheets into an audit evidence pack.

Related lab [L02 Confidential matter workspace](../../labs#l02)
