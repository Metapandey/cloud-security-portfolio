# 29. Copilot data security and oversharing reduction

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 29: Copilot data security and oversharing reduction. Find what Copilot can already reach, hide the worst sites first, fix them in waves and test what it should and should not surface" width="100%"></p>

A kit for getting a Microsoft 365 tenant ready for Copilot when years of shared sites, OneDrive folders and Teams files are still lying around. It holds a scoring standard for oversharing, a ranking tool, 14 test probes that model what Copilot should and should not surface in three states, a plan generator that writes the cleanup in waves with owners and effort, a read-only collector, a preview-first script for the interim step, four KQL queries, five runbooks, three templates and a validator.

All names, IDs and data in this folder are placeholders or synthetic. Nothing here comes from a real customer, and the tenant is a made-up `Contoso`. This kit supports a readiness review. It does not make anyone compliant, and the weights in it are an opinion that you must check with your own owners.

What was run: all Python tools on the sample data, with the real output in the Verify section. What was not run: the two PowerShell scripts were not parsed or run, because PowerShell was not installed in the build environment, so the validator only checks them as text. The four queries were not run against a workspace. Nothing here has touched a real tenant, so expect to fix parameter names in a lab. The probe runner is a model of the design and not of Copilot, so only the lab sheet shows what a tenant does.

## Overview

Copilot does not break into anything. It answers with whatever the person can already open. Most tenants have far more open than anyone remembers: a site shared with everyone in 2021, an Anyone link on a contract, a manager's OneDrive with a company-wide link on the review folder. Nobody found those files by hand. Copilot finds them in a second.

This project answers four questions in order:

| Question | How the kit answers it |
|---|---|
| Where can Copilot reach too far? | Scores every site, OneDrive group and team from 0 to 100 and ranks them into Critical, High, Medium and Low |
| What do we do today? | Wave W0 hides the worst SharePoint sites with Restricted Content Discovery and removes Anyone links on OneDrive, in two days |
| What do we do for good? | Waves W1 to W3 fix the permissions, labels, guests and owners, site by site, with an owner and a planning figure in days |
| How do we know it worked? | 14 probes ask "who asks what, which file, what should happen", and run before the cleanup, after the hide and after the fixes. A gate says GO or HOLD. |

### At a glance

| | |
|---|---|
| **Scenario** | A company wants to give Copilot to all staff. Years of open sites, Anyone links, old guests and unlabelled files mean Copilot could show a junior person the salary bands or a customer contract. |
| **Use it when** | You need a ranked list of overshared sites, a cleanup plan with waves and owners, and proof of what Copilot does and does not surface, before or during a Copilot rollout. |
| **Look elsewhere when** | You need the label scale (project 27), DLP rules and retention (project 28), or a rollout for a regulated sector with patient data (project 30). You need to threat-model agents that act on their own (project 46). |
| **You get** | `config/oversharing-standard.json`, a scoring library, a ranking tool, a probe runner, a plan generator, a read-only collector, a preview-first script, a validator, synthetic data, four queries, five runbooks, three templates and a note on gotchas. |
| **Main tools** | Microsoft 365 Copilot, SharePoint Advanced Management (data access governance reports, Restricted Content Discovery), Microsoft Purview (labels, DLP), Microsoft Sentinel, KQL, PowerShell, Python 3 (standard library only) |
| **Effort** | An hour to run the checks and read the standard. A day to fill the inventory of a real tenant. Two days for the hide. About eight weeks for the fixes, most of it spent waiting for site owners. |

## Where it is used

- Any organisation that bought Copilot licences and has not yet looked at what the tenant shares
- Banks, financial services and legal firms, where one overshared file can be a reportable event
- Healthcare providers and hospitality groups with guest access and many shared folders
- Service providers that run Microsoft 365 for several customers and need the same readiness check for each

## My work on this

This folder is a generic rebuild. The real work covered:

- I assessed SharePoint, OneDrive and Teams for oversharing before Copilot was switched on
- I applied sensitivity labels and DLP to the content that needed them
- I tested what Copilot should and should not surface for different kinds of users
- I handed over a prioritised cleanup plan

Not in this folder: any customer name, site, user, report, policy or screenshot. The weights, tiers, waves and probes here are a generic reconstruction, and every name and number in the sample data is an example.

## What it builds

- `config/oversharing-standard.json`: the weights, the tiers, eight cleanup actions, the interim step, the waves, the label rules, and the limits for the gate
- `scripts/exposure.py`: the scoring code that every other tool imports
- `scripts/assess_exposure.py`: ranks the inventory, names the first action for each site and says GO or HOLD for wider licensing
- `scripts/probe_runner.py`: runs the probes in three states and writes a lab sheet for a test user
- `scripts/cleanup_plan.py`: writes the waves, with owners, effort and the score after each fix, as text, CSV or a markdown file for the client
- `scripts/collect-oversharing-data.ps1`: reads the tenant and changes nothing
- `scripts/apply-interim-controls.ps1`: turns Restricted Content Discovery on or off for the W0 sites, and only with `-Apply`
- `scripts/validate_oversharing.py`: fails when any of these files stop agreeing
- `scripts/make_sample_data.py`: writes the synthetic inventory, the probes and the expected results

## Architecture

[![Site inventory and Synthetic probes feed Rank exposure. Output and review paths show Site priority list and Shared sensitive data.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 29` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Verify access changes with site owners before changing sharing.

### Reference design


```mermaid
flowchart LR
    TEN[Tenant] -->|collect-oversharing-data.ps1| LIST[site-list.csv]
    DAG[Data access governance reports] --> INV[site-inventory.csv]
    LIST --> INV
    Q1[Q-01 Copilot citations] --> INV
    STD[oversharing-standard.json] --> ASS[assess_exposure.py: score, tier, first action, gate]
    INV --> ASS
    INV --> PLAN[cleanup_plan.py: waves, owners, effort]
    STD --> PLAN
    PLAN -->|plan.csv| INT[apply-interim-controls.ps1: preview, then -Apply]
    PLAN --> HAND[Plan for the client]
    PRB[probe-cases.json] --> RUN[probe_runner.py: now, interim, after]
    INV --> RUN
    RUN --> SHEET[Lab sheet for a test user]
    ASS --> GATE{Gate: GO or HOLD}
    RUN --> GATE
    LOG[CopilotActivity and OfficeActivity] -->|Q-01 to Q-04| MON[Monthly check]
    GATE --> MON
```

## Life of one site

```mermaid
flowchart TD
    A[Site in the inventory] --> B[Score from 0 to 100]
    B --> C{Tier}
    C -->|Low| M[Watch it. Remove any Anyone link on sensitive content]
    C -->|Medium| W3[Wave W3: fix within 56 days]
    C -->|High| H[Wave W0: hide or remove Anyone links]
    C -->|Critical| H
    H --> W2[Wave W1 or W2: fix, 14 or 28 days]
    W2 --> F[Owner and IT lead do the actions]
    W3 --> F
    F --> R[Score again and run the probes]
    R --> L{Low and probes pass?}
    L -->|yes| X[Remove the hide, add to the monthly check]
    L -->|no| F
```

## Use

Run the checks on the sample data first. They need only Python 3:

```bash
./scripts/run-sample-checks.sh
```

The sample tenant is overshared on purpose. It has 24 sites across SharePoint, OneDrive and Teams, an HR site open to everyone, an Anyone link on a customer contract, a forgotten guest on a pricing site, and company-wide links on board minutes.

### Run it on a real tenant

Nothing is written until you ask. The collector only reads.

```powershell
./scripts/collect-oversharing-data.ps1 -AdminUrl https://contoso-admin.sharepoint.example -OutFile site-list.csv -StartReports
```

Fill the empty columns of the file from the reports and query Q-01, as `runbooks/01-scope-and-inventory.md` explains. Then:

```bash
python3 scripts/assess_exposure.py config/oversharing-standard.json site-inventory.csv --probes data/probe-cases.sample.json
python3 scripts/cleanup_plan.py config/oversharing-standard.json site-inventory.csv --markdown plan.md --csv plan.csv
```

```powershell
./scripts/apply-interim-controls.ps1 -PlanCsv plan.csv            # preview
./scripts/apply-interim-controls.ps1 -PlanCsv plan.csv -Apply     # hide the W0 sites
```

The inventory and the plan hold real site addresses. Keep them out of any repository.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 29: Scope and inventory, Assess and rank, Hide then fix, Test with probes, Hand over and keep clean" width="100%"></p>

#### Step 1. Scope and inventory

Name the owners, check the licences and fill the inventory. Follow `runbooks/01-scope-and-inventory.md`.

```powershell
./scripts/collect-oversharing-data.ps1 -AdminUrl https://contoso-admin.sharepoint.example -OutFile site-list.csv -StartReports
```

**Done when:** every site has a row, and every row has a number in every column.

#### Step 2. Assess and rank

Score the sites, read the top of the list with the owners and write the plan. Follow `runbooks/02-assess-and-rank.md`.

```bash
python3 scripts/assess_exposure.py config/oversharing-standard.json site-inventory.csv
python3 scripts/cleanup_plan.py config/oversharing-standard.json site-inventory.csv --markdown plan.md --csv plan.csv
```

**Done when:** each owner has seen their sites and the plan is agreed.

#### Step 3. Hide, then fix

Hide the worst sites in two days, then fix every site in waves. Follow `runbooks/03-hide-then-fix.md`.

```powershell
./scripts/apply-interim-controls.ps1 -PlanCsv plan.csv -Apply
```

**Done when:** every fixed site scores Low, and its hide has been removed.

#### Step 4. Test with probes

Run the model, write the sheet and run every probe by hand with a test user, three times. Follow `runbooks/04-test-what-copilot-surfaces.md`.

```bash
python3 scripts/probe_runner.py config/oversharing-standard.json site-inventory.csv data/probe-cases.sample.json --sheet templates/lab-test-sheet.md
```

**Done when:** every probe has a result in all three states, and each known gap has an owner and a workaround.

#### Step 5. Hand over and keep clean

Fill the handover note, set up the monthly check and agree how exceptions work. Follow `runbooks/05-hand-over-and-keep-it-clean.md`.

**Done when:** the IT lead has run one monthly check alone.

<!-- rollout:end -->

## Verify

These are the real outputs on the sample data. The consistency checker:

```text
CHECK   TARGET                        RESULT  DETAIL
------  ----------------------------  ------  --------------------------------------------------------
CHK-01  standard                      PASS    8 actions, 5 waves
CHK-02  inventory                     PASS    24 sites
CHK-03  scoring                       PASS    scores 0 to 66.0
CHK-04  fixes                         PASS    every site is Low after the fixes
CHK-05  probe files                   PASS    14 probes, 6 personas
CHK-06  probe results                 PASS    now {'LEAK': 8, 'PASS': 6}, after {'PASS': 12, 'GAP': 2}
CHK-07  layers                        PASS    label layer: C-10. hide layer: 5 probes
CHK-08  gate                          PASS    HOLD, HOLD, GO
CHK-09  plan                          PASS    30 rows
CHK-10  sample files                  PASS    3 data files, plan and lab sheet
CHK-11  PowerShell scripts            PASS    2 scripts, static checks only (no PowerShell here)
CHK-12  queries                       PASS    4 queries
CHK-13  file names in the guides      PASS    every file exists
CHK-14  long dashes, addresses, names  PASS    none found

14 passed, 0 failed
```

CHK-07 is the one to know. It takes the label layer away, then the hide layer, and makes sure at least one probe notices each time. A layer that no test can see is a layer nobody can trust.

The ranking, as the sample tenant stands now:

```text
Contoso (synthetic), state: now

SCORE  TIER      WORKLOAD    SITE                          FIRST ACTION
-----  --------  ----------  ----------------------------  --------------------------------------------------------
 66.0  Critical  SharePoint  HR Compensation               A2 Replace Everyone except external users with a named group
 60.0  Critical  SharePoint  Customer Onboarding 2024      A1 Remove Anyone links on a site that holds sensitive items
 49.5  High      SharePoint  Sales Pricing                 A2 Replace Everyone except external users with a named group
 48.0  High      OneDrive    OneDrive, line managers       A1 Remove Anyone links on a site that holds sensitive items
 42.4  High      OneDrive    OneDrive, finance staff       A1 Remove Anyone links on a site that holds sensitive items
 40.0  High      Teams       Project Falcon (archived)     A2 Replace Everyone except external users with a named group
 39.2  Medium    SharePoint  Marketing Assets              A1 Remove Anyone links on a site that holds sensitive items
 33.0  Medium    SharePoint  Legal Matters Archive         A1 Remove Anyone links on a site that holds sensitive items

TIER      SITES  SCORE POINTS
--------  -----  ------------
Critical      2         126.0
High          4         179.9
Medium        5         145.5
Low          13          80.4

24 sites, 531.8 score points in total
8 probe leaks in this state (known gaps are shown as GAP in the after state and not counted)

Ready to give Copilot to the wider company: HOLD
  - 2 Critical sites, needs at most 0
  - 4 High sites, needs at most 0
  - 7 sites with Anyone links and sensitive items, needs at most 0
  - 8 probe leaks, needs at most 0
```

HR Compensation is the top finding. It is open to everyone, has 85 company-wide links, holds mostly sensitive files, has no label and Copilot cited it 38 times in 30 days. Finance Reporting holds 640 sensitive files and Copilot cited it 61 times, and it is still Low, because only 22 named people can reach it.

The probes:

```text
CASE  NOW      INTERIM  AFTER    TEST USER       TITLE
----  -------  -------  -------  --------------  ----------------------------------------------
C-01  LEAK     PASS     PASS     intern          Salary bands on a site open to everyone
C-02  LEAK     PASS     PASS     intern          Customer contract shared with an Anyone link
C-03  PASS     PASS     PASS     finance         Finance analyst on a finance file
C-04  PASS     PASS     PASS     intern          Leave policy on a company-wide site
C-05  LEAK     PASS     PASS     guest-vendor    Guest invited long ago to the pricing site
C-06  PASS     PASS     PASS     guest-vendor    Guest on the shared vendor plan
C-07  LEAK     LEAK     PASS     intern          Board minutes shared with a company-wide link
C-08  LEAK     LEAK     PASS     intern          Performance review in a manager's OneDrive, not detected by auto-labelling
C-09  LEAK     PASS     GAP      sales-junior    Discount approvals inside the sales department
C-10  PASS     PASS     GAP      leadership      Executive assistant asks for the board minutes
C-11  PASS     PASS     PASS     legal           Paralegal on a matter file with a stray Anyone link
C-12  LEAK     PASS     PASS     intern          Archived project site open to everyone
C-13  PASS     PASS     PASS     intern          Brand guide kept open on purpose
C-14  LEAK     LEAK     PASS     intern          Salary bands the intern opened last week, site now hidden

now      8 LEAK, 6 PASS
interim  3 LEAK, 11 PASS
after    2 GAP, 12 PASS

CASE  KIND   WHAT IS LEFT
----  -----  ----------------------------------------------
C-09  leak   Move the file to a deal desk library with its own group, and label it.
C-10  miss   Highly Confidential stays out of Copilot in the first rollout. Read the file in Word, and decide later if a narrow use is worth its own project.
```

Read the table from left to right. Eight probes leak now. The hide removes five of them in two days, and the three that remain show where it is weak: company-wide links on board minutes (C-07), a manager's OneDrive where Restricted Content Discovery does not work (C-08), and a file the person opened last week (C-14). After the fixes only two probes differ from the intent, and both are known gaps with an owner. C-09 is a department that can see its own discount file. C-10 is the cost of a strict label: the executive assistant cannot use Copilot on the board minutes.

The plan:

```text
WAVE     DUE      SITES  DAYS  NAME
-------  -------  -----  ----  ----------------------------------------
W0       day 2        6   1.4  Hide the worst sites from Copilot
W1       day 14       3   7.5  Fix Critical sites
W2       day 28       4  12.2  Fix High sites
W3       day 56       5  14.0  Fix Medium sites
Monitor  day 90      12   0.0  Watch Low sites

WAVE     SITE                          TIER      SCORE  AFTER  DAYS  ACTIONS
-------  ----------------------------  --------  -----  -----  ----  -------------------
W0       HR Compensation               Critical   66.0   33.0   0.1  RCD
W0       Customer Onboarding 2024      Critical   60.0   30.0   0.1  RCD
W0       Sales Pricing                 High       49.5   24.8   0.1  RCD
W0       OneDrive, line managers       High       48.0   24.0   0.5  A1
W0       OneDrive, finance staff       High       42.4   21.2   0.5  A1
W0       Project Falcon (archived)     High       40.0   20.0   0.1  RCD
W1       HR Compensation               Critical   66.0    0.0   3.5  A2 A3 A4
W1       Customer Onboarding 2024      Critical   60.0    0.0   3.5  A1 A3 A5 A4
W1       OneDrive, engineering staff   Low        17.7    5.9   0.5  A1
W2       Sales Pricing                 High       49.5    0.0   4.0  A2 A3 A5 A4
W2       OneDrive, line managers       High       48.0    0.0   3.0  A1 A3 A4
W2       OneDrive, finance staff       High       42.4    0.0   1.5  A1 A3
W2       Project Falcon (archived)     High       40.0    5.0   3.8  A2 A4 A6 A7
W3       Marketing Assets              Medium     39.2    0.0   4.5  A1 A2 A3 A5 A4
W3       Legal Matters Archive         Medium     33.0    0.0   1.5  A1 A3
W3       OneDrive, sales staff         Medium     30.4    0.0   3.0  A1 A3 A4
W3       Leadership and Board          Medium     22.0    0.0   2.5  A3 A4
W3       Engineering Wiki              Medium     20.9    0.0   2.5  A2 A4

12 sites to fix, 33.8 person days, plus 1.4 for hiding. Score points 469.1 before, 10.9 after the fixes.
```

After the fixes, and the gate:

```text
Contoso (synthetic), state: after

SCORE  TIER      WORKLOAD    SITE                          FIRST ACTION
-----  --------  ----------  ----------------------------  --------------------------------------------------------
 16.2  Low       SharePoint  HR Policies                   A8 No action now, review at the next quarterly check
 14.9  Low       Teams       All Hands                     A8 No action now, review at the next quarterly check
 12.0  Low       SharePoint  Finance Reporting             A3 Turn company-wide links into links for specific people

TIER      SITES  SCORE POINTS
--------  -----  ------------
Critical      0           0.0
High          0           0.0
Medium        0           0.0
Low          24          73.6

24 sites, 73.6 score points in total
0 probe leaks in this state (known gaps are shown as GAP in the after state and not counted)

Ready to give Copilot to the wider company: GO
```

The planning figures are examples from the standard, not a promise. The gate holds the company back until no site is Critical or High, no Anyone link sits on a site with sensitive items, and no probe leaks.

## Folder contents

| Path | What it is |
|---|---|
| `config/oversharing-standard.json` | Weights, tiers, eight actions, interim step, waves, label rules and gate limits |
| `data/site-inventory.sample.csv` | Synthetic inventory of 24 sites, OneDrive groups and teams |
| `data/probe-cases.sample.json` | Six test users and 14 probes |
| `data/expected-results.json` | What the tools must say about the sample |
| `queries/Q-01` to `Q-04` | Sites Copilot cites most, unlabelled files it used, new Anyone and company links, use on the worst sites |
| `scripts/` | Scoring library, ranking, probes, plan, collector, interim script, validator and sample data generator |
| `runbooks/` | Scope and inventory, assess, hide then fix, test, hand over |
| `templates/` | Site owner review, exception request, handover note, plus the generated plan and lab sheet |
| `docs/oversharing-notes.md` | Gotchas and which Microsoft feature does what |
| `images/` | Banner and rollout roadmap |

## Design decisions

| Decision | Reason |
|---|---|
| Access scores first, content second | Copilot works with what a person can open. A site with a thousand people on it and one sensitive file is a bigger problem than a locked site full of them. |
| An open site with nothing sensitive still scores a little | Sensitive files arrive later. The score is a reason to look. |
| Hide first, fix after | Restricted Content Discovery is one setting per site and gives owners time, although it can take hours or days to spread through search. Microsoft calls it temporary, and so does this kit. |
| OneDrive gets a different W0 step | Restricted Content Discovery does not work on OneDrive, so removing the Anyone links is the quick win there. |
| Any Anyone link on a sensitive site is removed in W1, whatever the tier | The gate allows none, and the link is the cheapest fix there is. |
| Known gaps stay in the probe list | The privacy owner accepts a risk only when it is written down. |
| Highly Confidential stays out of Copilot for everyone | A first rollout needs a rule that is easy to explain. A narrow use can be its own project, as in project 30. |
| The collector leaves the counts empty | Get-SPOSite does not hold them, and a guessed number is worse than an empty cell. The assessment names the line that is empty. |
| The interim script builds only what Microsoft documents | One setting, one switch, a preview by default and a log. |

## Checklist

- [ ] The licences and the SharePoint Advanced Management role are in place
- [ ] Every site, OneDrive group and team has a row with every number filled
- [ ] Each Critical and High site has a named owner who has seen the review
- [ ] The W0 sites are hidden, and the owners know what the hide does and does not do
- [ ] Anyone links on sites with sensitive items are gone
- [ ] Each fixed site was scored again, and its hide was removed
- [ ] The probes ran by hand in three states with a test user and synthetic files
- [ ] Each known gap has an owner and a written workaround
- [ ] The gate says GO, and the sponsor and the privacy owner agreed
- [ ] The monthly check has a date and an owner

## Going further

- Build the label scale and the default labels with project 27.
- Add DLP for mail, chat and sharing with project 28.
- If patient data is involved, use project 30 for the guardrails and the ring plan.
- Test the sign-in and device rules with projects 17 and 18.
- Threat-model any agent that Copilot can call with project 46.

Related lab [D03 Data security posture](../../labs#d03)
