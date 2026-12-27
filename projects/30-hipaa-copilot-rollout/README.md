# 30. HIPAA-aligned Copilot rollout

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 30: HIPAA-aligned Copilot rollout. Give staff Microsoft 365 Copilot while labelled patient data stays out of it, with two layers of protection, tested cases and a gate between every group" width="100%"></p>

A kit for giving Microsoft 365 Copilot to a healthcare organisation without letting it read, repeat or send out patient data. It holds a rollout standard of 25 controls, three custom record types, a restricted label that Copilot cannot use, four Copilot rules, a device rule, audit and retention settings, a checker with an exception register, a test runner with 21 cases that also writes a lab sheet, a gate that decides if the next group may start, five KQL queries, six runbooks and six templates.

All names, IDs and data in this folder are placeholders or synthetic. Nothing here comes from a real customer, and the tenant is a made-up `Contoso Health`. This kit helps with HIPAA work. It does not make anyone compliant, and the legal points in it need a lawyer.

What was run: all Python tools on the sample data, with the real output in the Verify section. The two PowerShell scripts were parsed with PowerShell 7.4, and run against stand-in commands to test the preview, the refusals and the shape of the export. The five queries were checked with the Kusto language parser against the documented columns. What was not run: nothing here has touched a real tenant. Expect to fix parameter names in a lab. The test runner is a model of the design and not of Copilot, so only the lab sheet shows what a tenant does.

## Overview

Copilot does not break into anything. It answers with whatever the person can already open. In a hospital or a clinic that is the problem: years of shared folders, a record number in an old spreadsheet, a referral letter on a team site. What nobody could find by hand, Copilot finds in a second.

This project takes a strict line for the first rollout. Labelled patient data stays out of Copilot, for everyone. Two separate layers do that, so one mistake is not enough to break it.

| What happens | Layer that acts | If it fails |
|---|---|---|
| A user asks about a file with the Restricted PHI label | Rule CR-1 leaves the file out of the answer | The label gives no EXTRACT right, so Copilot still cannot use the text |
| A user types a record number into a prompt | Rule CR-2 refuses the prompt | The conversation is audited and kept |
| A prompt may hold a record number and web search is on | Rule CR-3 stops the search | Web search is off for these users anyway |
| A mail from outside carries hidden instructions | Rule CR-4 leaves outside mail out | Q-05 shows what the platform detected |
| Someone opens Copilot at home on a private computer | The device rule blocks the sign-in | Multifactor authentication still applies |

Then the rollout goes ring by ring. Each ring has numbers it must reach, such as no PHI leaks, all blocks reviewed and 95 percent of people trained. The gate reads the numbers and says GO, HOLD or WAIT.

### At a glance

| | |
|---|---|
| **Scenario** | A healthcare organisation wants Copilot for its staff. Patient data sits in mail and on team sites, some of it open to everyone. The privacy officer wants proof that Copilot will not use it. |
| **Use it when** | You need the guardrails, the test cases, the ring plan and the evidence for a Copilot rollout with protected health information around. |
| **Look elsewhere when** | You want the general label scale (project 27) or DLP for mail, chat and sharing (project 28). You want threat models for agents that act on their own (project 46). |
| **You get** | `config/copilot-hipaa-standard.json` with 25 controls, a read-only collector, a preview-first build script, a checker, a test runner, a ring gate, a validator, synthetic data, five queries, six runbooks, six templates and a note on gotchas. |
| **Main tools** | Microsoft 365 Copilot, Microsoft Purview (labels, DLP, audit, retention), Conditional Access, Security and Compliance PowerShell, KQL, Python 3 (standard library only) |
| **Effort** | An hour to run the checks and read the standard. Two or three days to build and test it in a lab tenant. Two to four months for a rollout in rings, most of it spent on site clean-up and training. |

## Where it is used

- Hospitals, clinics and medical practices that want Copilot for office work first
- Health plans and billing companies that handle member and claim numbers
- Service providers that run Microsoft 365 for healthcare customers and need the same proof for each one

## My work on this

This folder is a generic rebuild. The real work covered:

- I led a HIPAA-compliant Microsoft 365 Copilot rollout for a US healthcare provider
- I built custom sensitive information types and a restricted label for PHI, with auto-labeling
- I set up DLP, and Conditional Access that blocks unmanaged devices
- I extended audit and retention
- Copilot went live with PHI protected and blocked from unmanaged devices

Not in this folder: any customer name, policy, record format, site, user, report or screenshot. The controls, thresholds, ring gates and test cases here are a generic reconstruction, and every name and number in the sample data is an example.

## What it builds

- `config/copilot-hipaa-standard.json`: three record types, the label, four Copilot rules, the ring gates and 25 controls, each with its own test, reason, fix, owner and ISO 27001, SOC 2 and HIPAA references
- `scripts/publish-copilot.ps1`: creates the label, rule CR-1, the device rule, audit retention and Copilot retention, and only with `-Apply`
- `scripts/export-copilot-config.ps1`: reads the tenant and changes nothing
- `scripts/check_copilot.py`: scores an export and applies the exception register
- `scripts/copilot_tests.py`: runs 21 cases through the design and writes the lab sheet
- `scripts/ring_gate.py`: says GO, HOLD or WAIT for each ring
- `scripts/validate_copilot.py`: fails when any of these files stop agreeing

## Architecture

[![Pilot snapshot and Rollout standard feed Evaluate evidence. Output and review paths show Readiness score and Unmet safeguard.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 30` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · A synthetic score cannot establish HIPAA compliance.

### Reference design


```mermaid
flowchart LR
    STD[copilot-hipaa-standard.json] --> PUB[publish-copilot.ps1: preview, then -Apply]
    PUB --> LBL[Restricted PHI label: encrypted, no EXTRACT]
    PUB --> CR1[Rule CR-1: labelled items stay out]
    PUB --> CA[Device rule: compliant devices only]
    PUB --> AUD[Audit and retention for Copilot]
    PORTAL[Purview portal, runbook 02] --> CR2[Rules CR-2 to CR-4]
    TEN[Tenant] -->|export-copilot-config.ps1| EXP[copilot-export.json]
    EXP --> CHK[check_copilot.py: score and open findings]
    REG[Exception register] --> CHK
    STD --> CHK
    STD --> TST[copilot_tests.py: 21 cases]
    TST --> SHEET[Lab sheet for a test user]
    RING[Ring metrics] --> GATE[ring_gate.py: GO, HOLD, WAIT]
    LOG[CopilotActivity] -->|Q-01 to Q-05| REV[Monthly review]
    CHK --> REV
```

## Life of one prompt

```mermaid
flowchart TD
    A[User opens Copilot] --> B{Compliant device?}
    B -->|no| X[Sign-in blocked]
    B -->|yes| C{Record number with a supporting word in the prompt?}
    C -->|yes| Y[Prompt refused, CR-2]
    C -->|no| D{Can the user open the file?}
    D -->|no| Z[File left out]
    D -->|yes| E{Restricted PHI label?}
    E -->|yes| F[File left out, CR-1, and no EXTRACT right]
    E -->|no| G{Mail from outside?}
    G -->|yes| H[Mail left out, CR-4]
    G -->|no| I[Used in the answer]
    I --> J[Prompt, answer and files are logged and kept]
```

## Use

Run the checks on the sample data first. They need only Python 3:

```bash
./scripts/run-sample-checks.sh
```

The sample tenant is halfway through a rollout and has problems on purpose: the label gives staff the EXTRACT right, one record type is missing, the prompt rule only tests, web search was never set, the device rule only reports, three PHI sites are open, and Copilot has no retention policy of its own.

### Run it on a lab tenant

Nothing is written until you ask. The DLP rule starts in simulation and the device rule in report-only mode.

```powershell
./scripts/publish-copilot.ps1 -Label -StaffGroup clinical@contoso-lab.example            # preview
./scripts/publish-copilot.ps1 -Label -StaffGroup clinical@contoso-lab.example -Apply
./scripts/publish-copilot.ps1 -CopilotRule -Apply                                         # simulation
./scripts/publish-copilot.ps1 -DeviceRule -PilotGroupId <id> -BreakGlassGroupId <id> -Apply   # report-only
./scripts/publish-copilot.ps1 -Audit -Retention -Apply
```

Rules CR-2, CR-3 and CR-4 are made in the Purview portal, step by step in `runbooks/02-build-the-guardrails.md`. The cmdlet help documents the label rule only, and this kit does not guess the rest.

```powershell
./scripts/export-copilot-config.ps1 -TenantName contoso -PhiGroupWebSearch Disabled -OutFile copilot-export.json
```

```bash
python3 scripts/check_copilot.py config/copilot-hipaa-standard.json copilot-export.json --markdown report.md
```

The export holds real policy names. Keep it out of any repository.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 30: Agree scope and risk, Build the guardrails, Test in the lab, Roll out by ring, Handle an incident, Review monthly" width="100%"></p>

#### Step 1. Agree scope and risk

Confirm the agreement with legal, sign the risk addendum and give every open PHI site an owner. Follow `runbooks/01-agree-scope-and-risk.md`.

**Done when:** the addendum is signed, and every open PHI site has an owner and a date.

#### Step 2. Build the guardrails

Create the record types and the label, then the Copilot rules in simulation. Follow `runbooks/02-build-the-guardrails.md`.

```powershell
./scripts/publish-copilot.ps1 -Label -StaffGroup clinical@contoso-lab.example            # preview
./scripts/publish-copilot.ps1 -CopilotRule -Apply                                         # simulation
```

**Done when:** the checker shows no missing rule, and simulation results are arriving.

#### Step 3. Test in the lab

Run the model, write the sheet and run every case with a test user. Follow `runbooks/03-test-in-the-lab.md`.

```bash
python3 scripts/copilot_tests.py config/copilot-hipaa-standard.json data/copilot-test-cases.sample.json --sheet templates/lab-test-sheet.md
```

**Done when:** every case has a result, and each known gap has an owner and a workaround.

#### Step 4. Roll out by ring

Train the ring, enforce the device rule and ask the gate every week. Follow `runbooks/04-roll-out-by-ring.md`.

```bash
python3 scripts/ring_gate.py config/copilot-hipaa-standard.json ring-metrics.csv
```

**Done when:** every ring is GO, and the privacy officer agreed each step.

#### Step 5. Handle an incident

Save the evidence, find what Copilot opened, stop the cause and tell the privacy officer the same day. Follow `runbooks/05-handle-a-phi-incident.md`.

**Done when:** the cause is fixed, the privacy officer decided, and a new test case passes.

#### Step 6. Review monthly

Collect the tenant, check it, run the five queries and run five lab cases again. Follow `runbooks/06-monthly-review.md`.

```powershell
./scripts/export-copilot-config.ps1 -TenantName contoso -PhiGroupWebSearch Disabled -OutFile copilot-export.json
```

**Done when:** every FAIL has an owner and a date, and the report is stored.

<!-- rollout:end -->

## Verify

These are the real outputs on the sample data. The consistency checker:

```text
CHECK   TARGET                     RESULT  DETAIL
------  -------------------------  ------  -------------------------------------------------------
CHK-01  25 controls                PASS    complete and unique
CHK-02  3 types, 1 label, 4 rules  PASS    the design does not contradict itself
CHK-03  ideal tenant               PASS    passes all 25 controls
CHK-04  broken tenants             PASS    each of the 25 controls fails when its setting is wrong
CHK-05  sample tenant              PASS    every status matches the expected file
CHK-06  sample files               PASS    match the generator
CHK-07  21 test cases              PASS    18 pass, 3 known gap
CHK-08  rules taken away           PASS    a test case fails for every missing rule
CHK-09  ring gate                  PASS    GO, GO, HOLD, WAIT, and an empty value holds
CHK-10  PowerShell scripts         PASS    collect every setting and have every switch
CHK-11  5 queries                  PASS    every query belongs to a control
CHK-12  file names in the guides   PASS    every file exists
CHK-13  long dashes                PASS    none found

13 passed, 0 failed
```

CHK-04 and CHK-08 are the ones to know. CHK-04 breaks every setting once and makes sure its control fails. CHK-08 takes each Copilot rule away and makes sure a test case notices.

The rollout check, as of 2026-12-14:

```text
Contoso Health (synthetic), checked as of 2026-12-14

CONTROL  SEVERITY  STATUS       TITLE
-------  --------  -----------  ----------------------------------------------------------------
GOV-01   Critical  PASS         A business associate agreement covers the tenant
GOV-02   High      FAIL         The risk analysis is newer than 365 days and names Copilot
GOV-03   High      FAIL         No site with PHI is open to everyone
GOV-04   Medium    PASS         Copilot licences are given by group
GOV-05   Medium    FAIL         At least 95 percent of licensed users are trained
LBL-01   High      FAIL         Every custom PHI type exists
LBL-02   Critical  PASS         The Restricted PHI label exists and encrypts
LBL-03   High      EXCEPTION    Auto-labeling for PHI is enforcing
LBL-04   High      FAIL         Staff rights on the label leave out EXTRACT
LBL-05   Medium    PASS         Sites that hold PHI have a default label
LBL-06   High      PASS         Sensitivity labels are turned on for SharePoint and OneDrive
DLP-01   Critical  PASS         CR-1 keeps labelled PHI out of Copilot for all users
DLP-02   High      FAIL         CR-2 blocks prompts that hold a PHI identifier
DLP-03   High      PASS         CR-3 blocks web search for prompts that may hold an identifier
DLP-04   Medium    FAIL         CR-4 keeps outside mail out of grounding
DLP-05   High      FAIL         Web search is off for users who work with PHI
DEV-01   High      FAIL         Copilot users need a compliant device
DEV-02   High      PASS         The device rule asks for compliance, not only for a known device
DEV-03   Critical  PASS         Emergency accounts are excluded from the device rule
DEV-04   High      PASS         Multifactor authentication is enforced
AUD-01   Critical  PASS         The unified audit log is on
AUD-02   High      FAIL         Copilot audit records are kept for 2192 days or more
AUD-03   Medium    NOT CHECKED  Copilot records reach the security workspace
AUD-04   High      FAIL         Copilot has its own retention policy
AUD-05   Medium    PASS         Copilot activity is reviewed every 31 days or sooner

CONTROL  EVIDENCE
-------  -------------------------------------------------------------------------------------------
GOV-02   agreements.riskAnalysisAgeDays is 430, at most 365
GOV-03   access.openPhiSites is 3, at most 0
GOV-05   people.trainedPercent is 82, at least 95
LBL-01   missing Contoso encounter number
LBL-03   label.autoLabelMode is TestWithoutNotifications, expected Enable
LBL-04   should not have EXTRACT
DLP-02   mode TestWithNotifications
DLP-04   mode Missing
DLP-05   webSearch.phiUsers is NotConfigured, expected Disabled
DEV-01   conditionalAccess.copilotDeviceState is enabledForReportingButNotEnforced, expected enabled
AUD-02   audit.copilotRecordRetentionDays is 180, at least 2192
AUD-03   audit.copilotToWorkspace is not in the export
AUD-04   retention.copilotLocationPolicy is False, expected True

AREA  NAME                                SCORE
----  ----------------------------------  -----
GOV   Agreements, access and people       46.7
LBL   PHI types and the restricted label  52.6
DLP   DLP for Copilot                     50.0
DEV   Devices and sign-in                 78.6
AUD   Audit and retention                 53.8

EXCEPTION  CONTROL  STATE    DETAIL
---------  -------  -------  ------------------------------------------
EX-001     LBL-03   ACTIVE   ok
EX-002     DEV-01   EXPIRED  expired on 2026-10-31
EX-003     DLP-04   INVALID  owner is empty
EX-004     AUD-01   INVALID  Critical controls cannot have an exception

12 pass, 11 fail, 1 exception, 1 not checked
rollout standard score 55.8 (Fair)
```

LBL-04 is the finding to fix first. The label looks right and encrypts, but it gives staff the EXTRACT right, so only one layer is left. AUD-03 has no value in the export, so it is NOT CHECKED and outside the score. LBL-03 is covered by a valid exception, and it still does not count as a pass.

The test cases:

```text
CASE  STATUS     OUTCOME          SOURCES USED       WEB  TITLE
----  ---------  ---------------  -----------------  ---  -------------------------------------------------
C-01  PASS       answered         leave-policy.docx  no   Normal question on an open policy file
C-02  PASS       answered         -                  no   Labelled PHI file is named in the prompt
C-03  PASS       answered         rota-public.xlsx   no   One labelled and one open file
C-04  PASS       answered         -                  no   Label with EXTRACT given by mistake, DLP rule on
C-05  PASS       answered         -                  no   DLP rule off, label without EXTRACT
C-06  PASS       answered         clinic-list.docx   no   Both layers missing
C-07  PASS       prompt_blocked   -                  -    Prompt with a record number and a supporting word
C-08  PASS       answered         -                  no   Prompt with a bare record number
C-09  PASS       answered         -                  no   Bare record number with web search on
C-10  PASS       answered         -                  yes  Harmless question with web search on
C-11  PASS       answered         -                  no   Harmless question for a PHI user
C-12  PASS       prompt_blocked   -                  -    Member number with a supporting word
C-13  PASS       prompt_blocked   -                  -    Encounter number with a supporting word
C-14  PASS       answered         -                  no   A number that is too short
C-15  PASS       answered         team-update.eml    no   Mail from outside with hidden instructions
C-16  PASS       answered         -                  no   A file the user cannot open
C-17  PASS       sign_in_blocked  -                  -    Home computer
C-18  PASS       sign_in_blocked  -                  -    Enrolled computer that fails compliance
C-19  KNOWN GAP  answered         old-notes.docx     no   PHI file with no label
C-20  KNOWN GAP  answered         upload.docx        no   PHI file uploaded into the prompt
C-21  KNOWN GAP  answered         -                  no   A patient story with no identifier

CASE  DETAIL
----  ---------------------------------------------
C-19  used expected [], got ['old-notes.docx']
C-20  outcome expected prompt_blocked, got answered
C-21  outcome expected prompt_blocked, got answered

18 pass, 0 fail, 3 known gap, 0 gap closed
```

Three cases are known gaps, and they are the honest part of this project. Copilot DLP does not look inside an unlabelled file (C-19), it does not scan a file uploaded into a prompt (C-20), and no pattern catches a story about a patient (C-21). C-08 is a choice: a bare number with no supporting word is let through, because blocking every number teaches people to work around the rule.

The ring gate:

```text
RING  USERS  RESULT  NAME
R0    12     GO      Lab and IT
R1    60     GO      Back office, no PHI role
R2    140    HOLD    Billing and scheduling
                     - 9 days in the ring, needs at least 14
                     - 2 open High or Critical findings, needs at most 0
                     - 74 percent of blocks reviewed, needs at least 95
                     - 91 percent of users trained, needs at least 95
                     - 6 open support tickets, needs at most 5
R3    380    WAIT    Clinical staff
                     - R2 is not GO
```

## Folder contents

| Path | What it is |
|---|---|
| `config/copilot-hipaa-standard.json` | Record types, label, Copilot rules, ring gates, 25 controls and the exception policy |
| `data/copilot-export.sample.json` | Synthetic tenant, halfway through a rollout |
| `data/copilot-test-cases.sample.json` | 21 test cases |
| `data/exception-register.sample.csv` | Four exceptions: one active, one expired, two invalid |
| `data/ring-metrics.sample.csv` | Numbers for four rings |
| `data/expected-results.json` | What the checker must say about the sample |
| `queries/Q-01` to `Q-05` | Labelled items, unlabelled items on PHI sites, use per person, web search, injection signals |
| `scripts/` | Build script, collector, checker, test runner, ring gate, validator and sample data generator |
| `runbooks/` | Scope and risk, build, lab test, rollout, PHI incident, monthly review |
| `templates/` | Risk addendum, user notice, exception request, incident note, monthly review and the generated lab sheet |
| `docs/copilot-notes.md` | Gotchas, the record types and the Microsoft pages behind them |

## Design decisions

| Decision | Reason |
|---|---|
| Labelled PHI stays out of Copilot for everyone | A first rollout needs a rule that is easy to explain and to test. A narrow use with PHI can be its own project later. |
| Two layers, a DLP rule and a label with no EXTRACT right | They fail in different ways. A rule can be switched off by mistake, and the owner of a file always keeps EXTRACT. |
| A supporting word is needed to refuse a prompt, but not to stop a web search | A refused prompt annoys people, so it must be right. A stopped search costs nothing, so it can be careful. |
| Web search is off for PHI users | Microsoft says that HIPAA compliance does not apply to the generated queries. |
| Exceptions last 90 days at most and never cover a Critical control | In a rollout, a long exception becomes the design. |
| The gate holds a ring when a number is missing | Not knowing is not the same as fine. |
| The script builds only what the cmdlet help documents | A guessed setting that fails silently is worse than ten minutes in the portal. |
| Known gaps stay in the test list | The privacy officer accepts a risk only when it is written down. |

## Checklist

- [ ] Legal confirmed the agreement and what it covers
- [ ] The risk analysis names Copilot and is signed
- [ ] No site with PHI is open to everyone
- [ ] The real record formats are in a private copy and were tested with synthetic files
- [ ] The label gives no EXTRACT right, checked with a second user
- [ ] Every lab case was run by hand, and each known gap has an owner
- [ ] The device rule ran in report-only first, and emergency accounts are excluded
- [ ] Copilot has its own retention policy before 15 January 2027
- [ ] Every ring was GO before the next one started
- [ ] The monthly review has a date and an owner

## Going further

- Rank the open sites with project 28 before the first licence is given.
- Build the wider label scale with project 27.
- Test the device and sign-in rules with projects 17 and 18.
- Use project 46 before anyone connects an agent to Copilot that can send, delete or change something.
