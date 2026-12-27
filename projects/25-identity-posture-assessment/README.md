# 25. Identity posture assessment

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 25: Identity posture assessment. A scored review of Conditional Access, MFA, PIM, privileged roles, access reviews and guest access, with evidence for each finding and a ranked remediation plan" width="100%"></p>

A kit for assessing how well a Microsoft Entra ID tenant is set up for identity security, and for turning the result into findings a customer can act on. It scores 28 controls across six areas (Conditional Access, MFA, Privileged Identity Management, privileged roles, access reviews and guest access) as pass, partial or gap, attaches the evidence to each one and builds a ranked remediation plan with waves, effort and the score after each wave. It holds an assessment standard, a read-only PowerShell collector, a tenant scorer, a plan builder, a consistency checker, a generator for synthetic sample data, five KQL evidence queries, five runbooks, four templates and a note on gotchas.

All names, IDs and data in this folder are placeholders or synthetic. Nothing here comes from a real customer, and the tenant is a made-up `contoso.example` with an all-zero tenant ID. Terraform and Bicep are not used, because an assessment only reads. The Python tools were run on the sample data and their real output is in the Verify section, the JSON files were parsed, the Python files passed `py_compile` and the shell script passed `bash -n`. The checker was also run against a copy where one threshold was changed, and it failed as it should. The PowerShell collector is parsed and linted in this repository's GitHub Actions, but has not been run against a live tenant. It follows the Graph documentation, so expect to fix property names in a lab. The KQL was not run against a workspace. Five things need confirming in a lab before you trust them: the registration method names in the Graph report, the PIM role policy rule IDs, the access review recurrence fields, the operation names in `AuditLogs` and the `UserType` value in `IdentityInfo`. Test in a lab tenant before you run anything against a customer.

## Overview

Most identity risk is not a missing product. It is a setting that was never turned on, a policy left in report-only for six months, an admin role held permanently by someone who uses it twice a year, or a guest who left the project in 2023 and still has access. These are easy to miss because each one is small and the portal shows them in different places.

An identity posture assessment looks at all of them on one day and says where the tenant stands. This project gives that review a fixed shape. The standard lists 28 controls, each with a requirement, a severity, thresholds for pass and partial, the frameworks it supports (ISO 27001 Annex A, SOC 2 criteria and HIPAA safeguards), an owner, the fix and the effort. The collector reads the tenant with read-only Graph scopes and writes one JSON export. The scorer applies the standard to the export and gives each control a status with a line of evidence: the policy and its state, the count and the date. A control whose data is missing is marked NOT ASSESSED and left out of the score, so a collection problem never looks like a pass.

The result is useful to two readers. An executive gets a score, a rating, the top risks in plain words and the ranked plan. An engineer gets a list of what to change, in what order, with the project that explains the fix. The plan puts Critical findings in the first two weeks and shows the score after each wave, so the customer can see what the first 14 days buys.

### At a glance

| | |
|---|---|
| **Scenario** | A tenant has grown for years. Conditional Access has many policies, some in report-only. Admins hold standing roles. Guests were invited and never reviewed. Nobody can say, in one page, how good or bad the identity setup is, and an auditor, a cyber insurer or a new CISO is asking. |
| **Use it when** | You need a repeatable, evidence-based review of Conditional Access, MFA, PIM, privileged roles, access reviews and guest access, with findings the customer can check and a plan they can start on. |
| **Look elsewhere when** | You want to fix a finding rather than find it: Conditional Access staging (project 18), privileged access with PIM (project 19), lifecycle and guests (project 20), risk-based sign-in (project 22) or workload identities (project 23). For live detections on these same areas use project 24. For Microsoft 365 settings such as Exchange, SharePoint and Teams use project 26. For a full audit evidence pack across ISO 27001, SOC 2 and HIPAA use project 37. |
| **You get** | `config/assessment-standard.json` with 28 controls, a read-only collector, a scorer, a plan builder, a consistency checker, a synthetic tenant export, expected findings, five KQL evidence queries, five runbooks, four templates and a note on gotchas. |
| **Main tools** | Microsoft Entra ID, Microsoft Graph (PowerShell SDK and REST), KQL for Log Analytics and Sentinel, Python 3 (standard library only), Bash |
| **Effort** | An hour to run the sample checks and read the standard. A day to collect and score a lab tenant. About a week for a customer assessment: scope, collection, review with the customer and the report. The fixes take as long as the plan says, usually 8 to 12 weeks for the first three waves. |

## Where it is used

- Banking and finance teams that need to show an auditor or a regulator how privileged access, MFA and guest access are controlled, with dated evidence
- Healthcare and legal firms where a cyber insurer or a client questionnaire asks about admin MFA, standing roles and external sharing
- Hospitality, manufacturing and education organisations that have grown through acquisitions and inherited several generations of Conditional Access and guest policies
- Managed service providers that want one repeatable assessment to run for every new customer and again every quarter, with the score as the trend line

## My work on this

This folder is a generic rebuild. The real work covered:

- I assessed Conditional Access, MFA, PIM, privileged roles, access reviews and guest access for a financial-services client
- I delivered findings with evidence and a ranked remediation plan
- I scored each finding as pass, partial or gap

Not in this folder: any customer tenant, policy, user, export, finding, score or report, and any screenshots. The standard, thresholds, weights and wave rules here are a generic reconstruction, and the users, policies and counts in the sample data are examples.

## What it builds

- `config/assessment-standard.json`, the standard: 28 controls with requirement, severity, check name, thresholds, ISO 27001 / SOC 2 / HIPAA references, owner, fix, effort and the project that explains the fix, plus the scoring weights, rating bands and wave names
- `scripts/collect-export.ps1`, a read-only Microsoft Graph collector that writes the tenant export (not run)
- `scripts/assess.py`, which scores an export against the standard and writes a text table, JSON and a Markdown report
- `scripts/plan_remediation.py`, which ranks the partial and gap findings into waves and shows the projected score after each wave
- `scripts/check_assessment.py`, which fails when the standard, the queries, the collector or the expected findings drift apart
- `scripts/make_sample_data.py`, which regenerates the synthetic tenant export
- `data/tenant-export.sample.json` and `data/expected-findings.json`, a made-up tenant with deliberate weaknesses and the statuses it must produce
- `queries/Q-01` to `Q-05`, KQL that gives sign-in and audit evidence for the controls
- Five runbooks, four templates and `docs/posture-notes.md`

## Architecture

[![Tenant snapshot and Expected findings feed Verify assessment. Output and review paths show Regression results and Control mismatch.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 25` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Revisit weights when tenant scope or control requirements change.

### Reference design


```mermaid
flowchart LR
    TEN[Entra ID tenant, read-only Graph scopes] -->|collect-export.ps1| EXP[tenant-export.json]
    LOGS[SigninLogs, AuditLogs, IdentityInfo] -->|Q-01 to Q-05| EVI[Evidence files]
    STD[assessment-standard.json] --> SCORE[assess.py]
    EXP --> SCORE
    SCORE --> FIND[Findings: PASS, PARTIAL, GAP, NOT ASSESSED]
    EVI --> FIND
    FIND --> PLAN[plan_remediation.py: waves, effort, projected score]
    PLAN --> REP[Report: score, top risks, ranked plan]
    STD -->|check_assessment.py| CHK[Standard, queries, collector and samples agree]
    REP --> FIX[Fixes through projects 18 to 24]
    FIX -->|new export| EXP
```

## Review flow for one finding

```mermaid
flowchart TD
    A[Scorer gives a status and an evidence line] --> B{Evidence confirmed in the portal?}
    B -->|no| C[Fix the collector or the standard, score again]
    B -->|yes| D[Walk it through with the customer contact]
    D --> E{Customer disagrees?}
    E -->|no| F[Finding stands, goes into the ranked plan]
    E -->|yes, with a compensating control| G[Record the control and its owner, keep the status]
    E -->|risk accepted| H[Record who accepted it and until when, keep the status]
    G --> F
    H --> F
    F --> I[Fix, collect again, status changes only when the export changes]
```

## Use

Run the checks on the sample data first. They need only Python 3:

```bash
./scripts/run-sample-checks.sh
```

That runs the commands below:

```bash
python3 scripts/check_assessment.py config/assessment-standard.json --export data/tenant-export.sample.json --expected data/expected-findings.json
python3 scripts/assess.py config/assessment-standard.json data/tenant-export.sample.json --json findings.json --markdown findings.md
python3 scripts/plan_remediation.py config/assessment-standard.json findings.json --markdown plan.md
```

The sample tenant is made up: 92 enabled users (12 admin accounts, 66 ordinary members and 14 guests), seven Conditional Access policies, 17 role assignments, eight PIM role settings, two access reviews and a set of external collaboration settings. It is built to give a mix of results: passes for legacy authentication and guest MFA, partials where a policy is report-only or MFA is plain, and gaps where there is no user-risk policy, a guest holds an admin role and no domain restriction exists.

### Run it on a lab tenant

The collector uses read-only scopes. Run it in a lab tenant first, compare its output with the sample file and fix any property name that differs.

```powershell
./scripts/collect-export.ps1 -BreakGlassUpn breakglass01@contoso.example,breakglass02@contoso.example `
    -BreakGlassAlertExists -DomainRestrictionMode allowlist -OutFile tenant-export.json
python3 scripts/assess.py config/assessment-standard.json tenant-export.json --json findings.json --markdown findings.md
```

Production behaviour is the default: the collector asks only for read scopes, takes the break-glass list and the alert answer as inputs, and marks anything it cannot read as NOT ASSESSED instead of guessing. A lab run does not break anything, because nothing is written to the tenant. Leave out `-DomainRestrictionMode` if you do not know the setting, and GST-05 is reported as NOT ASSESSED. The export holds real user names when run on a real tenant. Keep it out of repositories.

### Run the evidence queries

Run each file in `queries/` in the Log Analytics workspace that holds the tenant's sign-in and audit logs, and save the output with the date. They are evidence for specific controls, named in the standard.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 25: Agree scope and read-only access, Collect one export, Score the tenant, Review findings with the customer, Rank the remediation plan, Fix and retest" width="100%"></p>

#### Step 1. Agree scope and read-only access

Fill in `templates/assessment-scope.md` and follow `runbooks/01-scope-and-access.md`. Ask for Global Reader and Security Reader only, never a write role.

```bash
cat templates/assessment-scope.md
```

**Done when:** the sponsor has signed the scope and read-only access is confirmed.

#### Step 2. Collect one export

Run the read-only collector in a lab first, then in the customer tenant. Follow `runbooks/02-collect-evidence.md`.

```powershell
./scripts/collect-export.ps1 -BreakGlassUpn breakglass01@contoso.example,breakglass02@contoso.example -BreakGlassAlertExists -DomainRestrictionMode allowlist -OutFile tenant-export.json
```

**Done when:** every section of the export has rows or a written reason, and the evidence index lists each file with its date.

#### Step 3. Score the tenant

Run the assessment on the export. Check each PARTIAL and GAP against the portal.

```bash
python3 scripts/assess.py config/assessment-standard.json tenant-export.json --json findings.json --markdown findings.md
```

**Done when:** every finding has an evidence line you have opened and confirmed.

#### Step 4. Review findings with the customer

Follow `runbooks/03-score-and-review-findings.md`. Change a status only when the evidence changes. Record accepted risks with `templates/finding-record.md`.

```bash
python3 scripts/check_assessment.py config/assessment-standard.json --export data/tenant-export.sample.json --expected data/expected-findings.json
```

**Done when:** every disagreement has a written outcome.

#### Step 5. Rank the remediation plan

Build the plan and write the report with `runbooks/04-write-the-report.md`.

```bash
python3 scripts/plan_remediation.py config/assessment-standard.json findings.json --markdown plan.md
```

**Done when:** each row names an owner, a wave and the project that explains the fix.

#### Step 6. Fix and retest

Follow `runbooks/05-remediate-and-retest.md`. After each batch of fixes, collect a new export and score it again.

```bash
python3 scripts/assess.py config/assessment-standard.json after.json --json after-findings.json
```

**Done when:** no Critical or High finding is a gap and the next assessment is booked.

<!-- rollout:end -->

## Verify

Run the checks on the sample data. These are the real outputs.

The consistency checker:

```text
CHECK   TARGET             RESULT  DETAIL
------  -----------------  ------  -----------------------------------
CHK-01  28 items           PASS    all items pass
CHK-02  28 items           PASS    all items pass
CHK-03  9 items            PASS    all items pass
CHK-04  domains and waves  PASS    6 domains, 4 waves
CHK-05  collector          PASS    writes all sections
CHK-06  sample data        PASS    28 statuses match the expected file
CHK-07  README paths       PASS    0 runbook and template paths exist

69 passed, 0 failed
```

The scorer:

```text
Contoso (synthetic), collected 2026-12-14T09:00:00Z

CONTROL  SEVERITY  STATUS   TITLE
-------  --------  -------  --------------------------------------------------------
CA-01    Critical  PARTIAL  MFA is enforced for all users
CA-02    High      PASS     Legacy authentication is blocked
CA-03    Critical  PARTIAL  Administrators must use phishing-resistant MFA
CA-04    High      PARTIAL  Policy exclusions are limited to break-glass accounts
CA-05    Medium    GAP      Report-only policies are not left running
CA-06    High      PASS     Guests are required to use MFA
CA-07    High      PASS     Sign-in risk is answered by a policy
CA-08    High      GAP      User risk is answered by a policy
MFA-01   High      PARTIAL  Nearly every enabled user has registered MFA
MFA-02   Critical  PARTIAL  Every administrator has registered MFA
MFA-03   High      GAP      Administrators hold a phishing-resistant method
MFA-04   Medium    PARTIAL  Few users rely on SMS or voice alone
PIM-01   Critical  PARTIAL  No permanent Global Administrators except break-glass
PIM-02   High      PARTIAL  Privileged roles are mostly eligible, not permanent
PIM-03   High      GAP      Activation needs MFA, a reason and a short window
PIM-04   Medium    PARTIAL  The most powerful roles need approval to activate
PIM-05   Medium    PARTIAL  Admins use separate admin accounts
ROLE-01  Medium    PASS     Between 2 and 5 accounts can reach Global Administrator
ROLE-02  Critical  GAP      No guest or service principal holds a privileged role
ROLE-03  High      PARTIAL  Break-glass accounts exist and their use raises an alert
AR-01    High      PASS     Privileged roles are reviewed every quarter
AR-02    Medium    PARTIAL  Guest access is reviewed at least every six months
AR-03    Medium    PARTIAL  Access review instances are completed on time
GST-01   Medium    PARTIAL  Only admins and guest inviters can invite guests
GST-02   Medium    PARTIAL  Guests have restricted directory permissions
GST-03   Medium    PARTIAL  Few guests are stale
GST-04   Low       PASS     Guests have a named sponsor
GST-05   Medium    GAP      Guest invitations are limited to named partner domains

DOMAIN  NAME                            SCORE
------  ------------------------------  -----
CA      Conditional Access              57.4
MFA     Multifactor authentication      38.5
PIM     Privileged Identity Management  40.0
ROLE    Privileged roles                35.0
AR      Access reviews                  71.4
GST     Guest access                    44.4

6 pass, 16 partial, 6 gap, 0 not assessed
overall score 48.1 (Weak)
```

Six controls pass, sixteen are partial and six are gaps, which gives a score of 48.1 and a rating of Weak. The sample was built so that a reader can trace each result. CA-01 is partial because the all-users MFA policy has been in report-only for 85 days, and the step-up policy for risky sign-ins does not count as the baseline. CA-06 passes because the guest policy is on. ROLE-02 is a gap because a guest holds Application Administrator and a service principal holds Global Administrator. PIM-03 is a gap because User Administrator can be activated without MFA. GST-05 is a gap because anyone's domain can be invited.

The ranked plan, which orders by wave, then priority, then effort:

```text
RANK  CONTROL  STATUS   PRIORITY  DAYS  QUICK  WAVE    TITLE
----  -------  -------  --------  ----  -----  ------  --------------------------------------------------------
1     ROLE-02  GAP      5.0       3            Wave 1  No guest or service principal holds a privileged role
2     MFA-02   PARTIAL  2.5       2            Wave 1  Every administrator has registered MFA
3     PIM-01   PARTIAL  2.5       3            Wave 1  No permanent Global Administrators except break-glass
4     CA-01    PARTIAL  2.5       5            Wave 1  MFA is enforced for all users
5     CA-03    PARTIAL  2.5       5            Wave 1  Administrators must use phishing-resistant MFA
6     PIM-03   GAP      3.0       2     yes    Wave 2  Activation needs MFA, a reason and a short window
7     CA-08    GAP      3.0       3            Wave 2  User risk is answered by a policy
8     MFA-03   GAP      3.0       15           Wave 2  Administrators hold a phishing-resistant method
9     CA-04    PARTIAL  1.5       2            Wave 2  Policy exclusions are limited to break-glass accounts
10    ROLE-03  PARTIAL  1.5       2            Wave 2  Break-glass accounts exist and their use raises an alert
11    PIM-02   PARTIAL  1.5       5            Wave 2  Privileged roles are mostly eligible, not permanent
12    MFA-01   PARTIAL  1.5       10           Wave 2  Nearly every enabled user has registered MFA
13    CA-05    GAP      2.0       2            Wave 3  Report-only policies are not left running
14    GST-05   GAP      2.0       2            Wave 3  Guest invitations are limited to named partner domains
15    GST-01   PARTIAL  1.0       1            Wave 3  Only admins and guest inviters can invite guests
16    GST-02   PARTIAL  1.0       1            Wave 3  Guests have restricted directory permissions
17    AR-03    PARTIAL  1.0       2            Wave 3  Access review instances are completed on time
18    PIM-04   PARTIAL  1.0       2            Wave 3  The most powerful roles need approval to activate
19    AR-02    PARTIAL  1.0       3            Wave 3  Guest access is reviewed at least every six months
20    GST-03   PARTIAL  1.0       3            Wave 3  Few guests are stale
21    PIM-05   PARTIAL  1.0       5            Wave 3  Admins use separate admin accounts
22    MFA-04   PARTIAL  1.0       8            Wave 3  Few users rely on SMS or voice alone

WAVE                    ROWS  EFFORT DAYS  SCORE AFTER
----------------------  ----  -----------  -----------
Wave 1 (days 0 to 14)   5     18           66.7
Wave 2 (days 15 to 45)  7     39           85.2
Wave 3 (days 46 to 90)  10    29           100.0
Backlog                 0     0            100.0

22 row(s), 86 effort days in total, 1 quick win(s)
```

Quick wins are rows with priority 3 or more and two days of effort or less. In the sample there is one: requiring MFA and a short window on role activation.

Checking the checker: changing the `maxDays` threshold of CA-05 from 30 to 90 in a copy of the standard makes it print `CHK-06  sample data  FAIL  differs: CA-05`, because the two report-only policies are no longer old enough to count. Removing `domainRestrictionMode` from a copy of the export makes the scorer print `GST-05  Medium  NOT ASSESSED` and report `6 pass, 16 partial, 5 gap, 1 not assessed`, with the score recalculated without it.

On a real tenant, the assessment is working when each evidence line can be opened in the portal and matches, the NOT ASSESSED list is short and explained, and the customer contact has seen every PARTIAL and GAP.

## Folder contents

| Path | What it is |
|---|---|
| `config/assessment-standard.json` | 28 controls, thresholds, framework references, owners, fixes, scoring weights, ratings and waves |
| `data/tenant-export.sample.json` | Synthetic tenant export with deliberate weaknesses |
| `data/expected-findings.json` | The findings the scorer must give on the sample export |
| `queries/Q-01` to `Q-05` | Legacy sign-ins, single-factor sign-ins, report-only impact, stale guests and role assignment changes |
| `scripts/collect-export.ps1` | Read-only Graph collector. Not run |
| `scripts/assess.py` | Scores an export. Text, JSON and Markdown output |
| `scripts/plan_remediation.py` | Ranked plan with waves, effort and projected score |
| `scripts/check_assessment.py` | Keeps the standard, queries, collector and sample findings in step |
| `scripts/make_sample_data.py` | Regenerates the synthetic export |
| `scripts/run-sample-checks.sh` | Runs everything on the sample data |
| `runbooks/` | Scope and access, collect evidence, score and review, write the report, remediate and retest |
| `templates/` | Assessment scope, evidence request, finding record and report outline |
| `docs/posture-notes.md` | Gotchas: report-only age, group roles, licences, break-glass inputs and the export |

## Design decisions

| Decision | Reason |
|---|---|
| One standard file feeds the scorer, the plan and the checker | Thresholds written in three places drift. The checker fails when a control is incomplete or the sample results change. |
| Three statuses, with NOT ASSESSED outside the score | Pass, partial and gap are easy to explain. A missing data source must not look like a pass or drag the score down for the wrong reason. |
| Report-only counts as partial, not pass | A policy in report-only protects nothing. Partial credit shows that the work is half done. |
| A risk-based policy cannot satisfy a baseline control | A rule that asks for MFA only at medium risk leaves most sign-ins without MFA. Counting it would give a false pass. |
| Severity weights are 5, 3, 2 and 1 | Admin MFA and permanent Global Administrators matter more than a missing guest sponsor. The weights are in the standard, so a customer can change them. |
| Waves come from severity, rank inside a wave from priority and effort | Critical items go first even if they are partial. Inside a wave, a larger gap and a smaller effort go first. |
| Projected score after each wave | It shows the customer what the first 14 days buys, which helps agree the order of work. |
| Evidence is text with an object name, a value and a date | Text can be checked, diffed and kept. Screenshots go stale and often contain names. |
| The collector asks only for read scopes and takes break-glass and alert answers as inputs | The assessment cannot change the tenant, and Graph cannot know which accounts are break-glass. |
| The scorer reads one flat JSON export | The same file works for a lab run, a customer-supplied export and the sample. It also lets you score without Graph access. |
| The standard names the fixing project for each control | A finding without a next step is a complaint. The plan points to the project that explains the change. |

## Checklist

- [ ] The scope record is signed off, access is read-only and the evidence storage location is agreed
- [ ] The collector ran in a lab tenant first and its output matches the shape of the sample file
- [ ] Every section of the export has rows, or the empty section is explained and marked NOT ASSESSED
- [ ] The break-glass list, the alert answer and the dedicated-admin rule came from the customer
- [ ] The five evidence queries ran in the right workspace and the output is stored with its date
- [ ] Every PARTIAL and GAP evidence line was opened in the portal and confirmed
- [ ] The customer contact has seen every finding, and every disagreement has a written outcome
- [ ] The export is stored as confidential and is not in any repository
- [ ] The report names an owner, a wave and a fixing project for each plan row
- [ ] The next assessment is booked and the first one is kept as the baseline

## Going further

- Feed the rule list and closing reasons from project 24 into this assessment, to score whether detections exist for the same areas.
- Add controls for named locations, device compliance and Intune enrolment once project 32 is in place.
- Add a workload identity section from project 23: stale secrets, unowned apps and apps with directory-wide permissions.
- Expand role-assignable groups in the collector so group-based role holders appear in the counts.
- Keep each export and findings file and chart the score by domain every quarter.
- Map the controls to a customer's own control framework in the standard, and use project 37 to turn the findings into an audit evidence pack.
- Run the plan as a project: wave 1 in two weeks, then collect again and show the score move.

Related lab [D01 Compliance evidence pipeline](../../labs#d01)
