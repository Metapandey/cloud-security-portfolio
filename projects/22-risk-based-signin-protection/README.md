# 22. Risk-based sign-in protection

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 22: Risk-based sign-in protection. Entra ID Protection and Conditional Access staged responses: MFA, self-remediation, password change or block, with a support desk path for false positives" width="100%"></p>

A kit for answering risky sign-ins in proportion: ask for MFA when a sign-in looks odd, make a user change their password when the account itself looks stolen, block admins, and give the support desk a clear way to clear false alarms. It holds a response standard, four Conditional Access policy templates with a renderer and a dry-run-first deploy script, a readiness check for self-remediation, a rollout gate for report-only results, a triage tool for risky users, eight KQL queries, six runbooks and three templates.

All names, IDs and data in this folder are placeholders or synthetic. Nothing here comes from a real customer, and the group IDs in `config/params.example.json` are examples that the deploy script refuses to apply. Terraform, Bicep and PowerShell are not used. The five Python tools were run on the sample data and their real output is in the Verify section, the JSON files were parsed, the Python files passed `py_compile` and the shell scripts passed `bash -n`. The apply path of `deploy-policies.sh` was run against a stub `az` command that records each call and returns a made-up policy ID, so the create, update and refusal logic was exercised, but nothing was sent to a tenant. The KQL queries were not run. Microsoft Learn confirms that risk conditions need Microsoft Entra ID P2, that a user without a registered method is blocked, that password writeback is needed for synced users and that a sign-in risk policy with MFA is the recommended form. Four things were not checked against a live tenant and need confirming in a lab: the exact Graph body accepted for `passwordChange` with `mfa` under AND, whether the portal adds session controls to the user risk policy by itself, the `Require risk remediation` control that Microsoft now offers as an alternative, and the table and column names in the KQL. Test in a lab tenant before anything reaches production users.

## Overview

Identity Protection scores every sign-in and every account. Most teams switch it on and then do one of two things. They leave the detections to pile up in a report nobody reads, or they add a policy that blocks every risky sign-in and spend the next month unblocking sales staff who were on a hotel network. Both come from the same gap: nobody wrote down what should happen at each level of risk, who can clear it themselves and who needs a person.

This project writes the answer down and checks it. Medium sign-in risk asks for MFA, which the user can complete alone and which closes the risk. High user risk asks for MFA and a secure password change, which also closes the risk. Admins are blocked at high risk because an admin should not be able to clear their own alarm. A readiness check lists the users who would be stuck, because Microsoft blocks a user with no registered method and needs an administrator to help. A rollout gate reads report-only results and gives each policy and ring a GO, HOLD or STOP. A triage tool sorts the risky users report into five dispositions with a response time, using travel records, approved VPN egress and device enrolment dates, so the support desk calls back only the cases that look explainable and an analyst takes the rest.

### At a glance

| | |
|---|---|
| **Scenario** | Sign-ins and accounts are scored for risk. The business wants stolen credentials and odd sign-ins answered automatically, without locking out a traveller or flooding the support desk with calls. |
| **Use it when** | You have Microsoft Entra ID P2 and want risk-based Conditional Access with a safe rollout, a list of who cannot self-remediate, and a written path for the desk to clear false positives. |
| **Look elsewhere when** | You design the wider Conditional Access model and report-only rollout for admins, staff, guests and devices (projects 17 and 18), cut standing admin roles (project 19), write detections and playbooks for password spray, OAuth consent and account compromise (project 24), run a full incident (project 38), or protect service principals and app registrations (project 23). |
| **You get** | A response standard in `config/risk-standard.json`, four policy templates (`CA-22-01` to `CA-22-04`), a renderer and deploy script that start in report-only, a policy linter (nine checks), a readiness check (five checks), a rollout gate, a triage tool, eight KQL queries, six runbooks, three templates and a note on gotchas. |
| **Main tools** | Microsoft Entra ID Protection, Conditional Access, Microsoft Graph through `az rest`, KQL in Log Analytics and Sentinel, Python 3, Bash |
| **Effort** | A day to run the checks and put the policies in report-only in a lab. Two to three weeks to move a production tenant through the rings, because each ring needs 14 days of report-only data. |

## Where it is used

- Banking and finance teams that must show an auditor that a stolen password is answered automatically, and that every dismissed risk has a case record
- Healthcare and legal firms with staff who travel, work from clinics and client sites, and sign in from many networks
- Education organisations and hospitality or manufacturing groups with seasonal staff who join without MFA and are the first to be stuck by a risk policy
- Managed service providers that need the same risk response and the same desk script in every customer tenant

## My work on this

This folder is a generic rebuild. The real work covered:

- I used Entra ID Protection and Conditional Access to stage responses to risky sign-ins: MFA, self-remediation, password change or block
- I handled false positives for the support desk

Not in this folder: any customer tenant, user, risk detection, support ticket or policy, real sign-in or risk logs, the actual thresholds and exclusions used, and any figures from the engagements. The users, countries, dates and counts are examples.

## What it builds

- `config/risk-standard.json`, the standard: the response ladder, readiness limits, rollout gate, triage rules and SLAs
- `policies/`, four Conditional Access templates: `CA-22-01` MFA at medium or high sign-in risk, `CA-22-02` MFA and secure password change at high user risk, `CA-22-03` and `CA-22-04` block admins at high sign-in risk and high user risk
- `render_policies.py` and `deploy-policies.sh`, which fill the templates, scope them to a ring, keep them in report-only and create them after a dry run
- `policy_lint.py`, which checks policies or a tenant export against the standard (`RP-01` to `RP-09`)
- `readiness_check.py`, which finds users who cannot self-remediate (`RD-01` to `RD-05`)
- `rollout_gate.py`, which reads report-only results and gives each policy and ring a verdict
- `triage.py`, which sorts risky users into a disposition, a response time and a reason
- Eight KQL queries, six runbooks, three templates and `docs/risk-notes.md`

## Architecture

[![Risk policies and Risk standard feed Evaluate policy. Output and review paths show Readiness evidence and Missing safeguard.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 22` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Measure false positives with a representative reporting period.

### Reference design


```mermaid
flowchart LR
    SIG[Sign-in] --> IDP[Entra ID Protection: sign-in risk and user risk]
    IDP --> CA{Conditional Access CA-22}
    STD[risk-standard.json] --> LINT[policy_lint.py and render_policies.py]
    LINT --> CA
    CA -->|medium or high sign-in risk| MFA[Require MFA, risk closes on success]
    CA -->|high user risk| PWD[Require MFA and secure password change]
    CA -->|admin at high risk| BLK[Block, analyst clears]
    MFA --> LOGS[Sign-in and risky user logs]
    PWD --> LOGS
    BLK --> LOGS
    LOGS --> TRI[triage.py and KQL]
    TRI -->|findings go back| STD
```

## Risky user triage flow

```mermaid
flowchart TD
    A[Risky users report plus travel, egress and device context] --> B{Break-glass account?}
    B -->|yes| I1[INVESTIGATE, analyst, 4 hours]
    B -->|no| C{Already remediated?}
    C -->|yes| R[REMEDIATED, note in weekly review]
    C -->|no| D{Compromise-type detection?}
    D -->|yes| X[CONFIRM_COMPROMISED: analyst approves confirm, revoke sessions, reset, incident]
    D -->|no| E{Admin or high risk?}
    E -->|yes| I2[INVESTIGATE, never dismissed on context alone]
    E -->|no| F{Every event explained by context?}
    F -->|no| I3[INVESTIGATE]
    F -->|yes, medium| S[SUPPORT_CALLBACK: desk calls back, verifies, dismisses or escalates]
    F -->|yes, low| W[WAIT, review in 7 days]
```

## Use

Run the checkers on the sample data first. They need only Python 3:

```bash
./scripts/run-sample-checks.sh
```

That runs the commands below. The checkers exit 1 because the sample data holds deliberate problems:

```bash
python3 scripts/policy_lint.py config/risk-standard.json policies
python3 scripts/policy_lint.py config/risk-standard.json data/ca-policies.sample.json --today 2026-12-01
python3 scripts/readiness_check.py config/risk-standard.json data/auth-methods.sample.json
python3 scripts/rollout_gate.py config/risk-standard.json data/report-only-results.sample.json
python3 scripts/triage.py config/risk-standard.json data/risk-events.sample.json data/context.sample.json --today 2026-12-02
python3 scripts/render_policies.py config/params.example.json --out build
```

The sample tenant is made up and "as found": an old risk policy that only covers browsers and does not exclude break-glass, a user risk policy with password change and no MFA, a block-everyone risk policy, 120 users of whom 10 have no MFA method and 10 have no SSPR registration, password writeback switched off with 43 synced users, report-only results where one ring prompts too often and one policy touches a break-glass account, and eleven risky users from a leaked credential to a traveller.

### Deploy to a tenant

Use a lab tenant with Microsoft Entra ID P2 first.

```bash
az login
cp config/params.example.json params.json     # put your group and role IDs in this copy, never commit it
python3 scripts/render_policies.py params.json --ring 0 --out build
./scripts/deploy-policies.sh build             # dry run, calls nothing
./scripts/deploy-policies.sh build --apply     # creates or updates the policies in report-only
```

The signed-in identity needs consent for `Policy.ReadWrite.ConditionalAccess` and a role that allows it, such as Conditional Access Administrator.

Production behaviour is the default wherever it cannot break a lab. Every policy starts in report-only, the break-glass group is excluded from all of them, and a build made from the example IDs is refused by `--apply`. Enforcing needs `--state enabled --change-record CHG-0042` when rendering and `CHANGE_RECORD` in the environment when deploying. For a lab with one person, put one group in `RING_GROUPS`, render with `--ring 0` and add yourself to it. The admin policies are role based, so in a lab keep them in report-only until a test admin and a break-glass account exist.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 22: Define the response ladder, Stage in report-only, Check self-remediation readiness, Run the support desk path, Enforce and keep a way back, Review and tune weekly" width="100%"></p>

#### Step 1. Define the response ladder

Follow `runbooks/01-define-the-response-ladder.md`. Agree the ladder, the break-glass group, the rings and the support desk SLAs with the security lead.

```bash
python3 scripts/policy_lint.py config/risk-standard.json policies
```

**Done when:** the standard is signed off, the lint shows no findings and the desk has the callback script.

#### Step 2. Stage in report-only

Follow `runbooks/02-stage-in-report-only.md`. Render ring 0, read the dry run, apply, and move up a ring every 14 days.

```bash
python3 scripts/render_policies.py params.json --ring 0 --out build
./scripts/deploy-policies.sh build
./scripts/deploy-policies.sh build --apply
python3 scripts/rollout_gate.py config/risk-standard.json exports/report-only-results.json
```

**Done when:** every ring you want to enforce shows GO and nobody in the would-fail list has a business need.

#### Step 3. Check self-remediation readiness

Follow `runbooks/03-self-remediation-readiness.md`. Export the registration report and fix every user who could not clear their own risk.

```bash
python3 scripts/readiness_check.py config/risk-standard.json exports/auth-methods.json
```

**Done when:** the ring has no RD-01 or RD-02 finding and coverage meets the standard.

#### Step 4. Run the support desk path

Follow `runbooks/04-support-desk-false-positives.md`. Sort the risky users, call back the explained ones and send the rest to an analyst.

```bash
python3 scripts/triage.py config/risk-standard.json exports/risky-users.json exports/context.json
```

**Done when:** every case has a record and no high risk user was dismissed on context alone.

#### Step 5. Enforce and keep a way back

Follow `runbooks/05-enforce-and-roll-back.md`. Enforce one ring with a change record and watch the first day.

```bash
python3 scripts/render_policies.py params.json --ring 1 --state enabled --change-record CHG-0042 --out build
CHANGE_RECORD=CHG-0042 ./scripts/deploy-policies.sh build --apply
```

**Done when:** the ring has run a week with no stuck user and the change record is closed.

#### Step 6. Review and tune weekly

Follow `runbooks/06-weekly-review-and-tuning.md`. Run the lint on a fresh policy export and read the dismissal and detection queries.

```bash
python3 scripts/policy_lint.py config/risk-standard.json exports/ca-policies.json
```

**Done when:** the weekly run takes under an hour and no open risky user is without an owner.

<!-- rollout:end -->

## Verify

Run the checkers on the sample data. These are the real outputs.

The policy templates against the standard:

```text
4 polic(ies) read from policies
no findings
```

A tenant export "as found", with the clock fixed to 2026-12-01:

```text
5 polic(ies) read from data/ca-policies.sample.json
SEVERITY  CHECK  TARGET                             DETAIL
--------  -----  ---------------------------------  -------------------------------------------------------------------------------------------------------------
HIGH      RP-01  Risk MFA (old)                     targets all users and does not exclude the break-glass group
HIGH      RP-03  tenant                             no enforced policy requires MFA at sign-in risk medium
HIGH      RP-04  User risk password change          password change must be paired with MFA under AND, or Graph and the sign-in flow reject it
MEDIUM    RP-02  Risk MFA trial (low and up)        in report-only for 122 days, standard 45. Enforce it or remove it
MEDIUM    RP-06  Block risky sign-ins for everyone  blocks every targeted user at risk, so each one needs an admin to unblock. Use MFA or password change instead
MEDIUM    RP-08  Risk MFA (old)                     client app types are ['browser'], so other clients skip the policy
LOW       RP-07  Risk MFA trial (low and up)        low risk is included. Expect prompts with little security value

7 finding(s): 3 high, 3 medium, 1 low
```

The readiness check:

```text
RING                USERS  MFA   SSPR
------------------  -----  ----  ----
0 IT team           10     100%  100%
1 Pilot users       20     95%   95%
2 First staff wave  40     95%   92%
3 Everyone          50     86%   88%

SEVERITY  CHECK  TARGET  DETAIL
--------  -----  ------  --------------------------------------------------------------------------------------------
HIGH      RD-01  ring 1  1 user(s) with no MFA method: pilot07
HIGH      RD-01  ring 2  2 user(s) with no MFA method: staff09, staff28
HIGH      RD-01  ring 3  7 user(s) with no MFA method: user03, user08, user15 and 4 more
HIGH      RD-02  tenant  43 synced user(s) and password writeback is off, so a secure password change cannot complete
HIGH      RD-05  ring 1  MFA coverage 95%, standard 98%
HIGH      RD-05  ring 2  MFA coverage 95%, standard 98%
HIGH      RD-05  ring 3  MFA coverage 86%, standard 98%
MEDIUM    RD-03  ring 1  1 user(s) with no SSPR registration: pilot13
MEDIUM    RD-03  ring 2  3 user(s) with no SSPR registration: staff05, staff22, staff31
MEDIUM    RD-03  ring 3  6 user(s) with no SSPR registration: user04, user11, user12 and 3 more
MEDIUM    RD-04  admins  1 admin(s) rely on weak methods only: admin.omar
MEDIUM    RD-05  ring 1  SSPR coverage 95%, standard 98%
MEDIUM    RD-05  ring 2  SSPR coverage 92%, standard 98%
MEDIUM    RD-05  ring 3  SSPR coverage 88%, standard 98%

14 finding(s): 7 high, 7 medium
```

The rollout gate on the report-only results:

```text
POLICY    RING  VERDICT  DAYS  SIGN-INS  PROMPT  WOULD FAIL  NOTE
--------  ----  -------  ----  --------  ------  ----------  -------------------------------------------------------------------------------------------------
CA-22-01  0     GO       15    1800      1.3%    0           ready to enforce
CA-22-01  1     GO       15    6000      1.9%    0           ready to enforce
CA-22-01  2     HOLD     14    12600     7.4%    2           prompt rate 7.4% is above 5.0%; 2 user(s) with a business need would be blocked: staff09, staff28
CA-22-01  3     HOLD     6     12000     1.4%    0           only 6 days of data, need 14
CA-22-02  0     STOP     15    1800      0.2%    1           break-glass account would be affected, fix the exclusion
CA-22-02  1     HOLD     15    6000      0.1%    0           an earlier ring is not GO
CA-22-02  2     HOLD     15    13500     0.2%    0           an earlier ring is not GO
CA-22-02  3     HOLD     15    30000     0.2%    0           an earlier ring is not GO
CA-22-03  0     GO       15    1800      0.0%    0           ready to enforce
CA-22-04  0     HOLD     15    1800      0.0%    1           1 user(s) with a business need would be blocked: admin.omar

3 of 10 policy and ring pairs are GO
```

The triage of the risky users:

```text
USER           RISK    DISPOSITION          SLA   WHY
-------------  ------  -------------------  ----  ----------------------------------------------------------------------
maria.silva    high    CONFIRM_COMPROMISED  1h    leakedCredentials
r.patel        high    CONFIRM_COMPROMISED  1h    passwordSpray
s.martin       high    CONFIRM_COMPROMISED  1h    maliciousIPAddress
admin.lee      medium  INVESTIGATE          4h    admin account
breakglass-01  medium  INVESTIGATE          4h    break-glass account has a risk event
c.davies       medium  INVESTIGATE          4h    not explained: anonymizedIPAddress from VN, unfamiliarFeatures from BR
l.wong         high    INVESTIGATE          4h    high risk is never dismissed on context alone
j.okafor       medium  SUPPORT_CALLBACK     24h   travel record covers DE
p.nguyen       medium  SUPPORT_CALLBACK     24h   IP is the Contoso approved VPN egress
t.brown        low     WAIT                 168h  new device enrolled in the last week and MFA completed
a.khan         medium  REMEDIATED           -     userPassedMFADrivenByRiskBasedPolicy

3 confirm compromised, 4 investigate, 2 support callback, 1 wait, 1 remediated
CONFIRM_COMPROMISED: analyst approves: confirm compromised, revoke sessions, reset credentials, open incident
INVESTIGATE: analyst reviews sign-ins and sessions before any dismiss
SUPPORT_CALLBACK: desk calls the number on file, runs the script, then dismisses or escalates
WAIT: no action. Review again if the risk level rises
```

The renderer and deploy script. The dry run lists the four policies in report-only, and the apply step refuses a build that still holds the example IDs:

```text
4 policies written to build
note: params still hold example IDs for groups, so the build cannot be applied
dry run: would create or update 'CA-22-01 Sign-in risk medium or high requires MFA' (enabledForReportingButNotEnforced)
dry run: would create or update 'CA-22-02 User risk high requires MFA and secure password change' (enabledForReportingButNotEnforced)
refusing to apply: the build holds the example IDs
```

Every row has a reason. The old browser-only policy does not exclude break-glass and skips every other client, the password change policy has no MFA under it, and the block-everyone policy would lock out each risky user until an admin steps in. In the readiness check ring 3 is the problem: seven users have no MFA method, so a medium risk sign-in for them is a block and a call to the desk, and 43 synced users cannot finish a secure password change while writeback is off. In the gate, ring 2 prompts 7.4 percent of sign-ins and would fail two people with no MFA, so it is HOLD, ring 3 has only six days, and the break-glass account showing up under the user risk policy is a STOP because the exclusion is wrong. In the triage, three users have compromise-type detections and need an analyst now, the traveller and the user on the approved VPN are desk callbacks, and the user whose risk the MFA prompt already closed needs nothing.

Next, the apply path. It was run against a stub `az` that logs each call and returns one made-up policy ID. With real looking IDs and ring 1 it updated the policy whose name matched, created the other three and sent only report-only bodies. With `--state enabled` and no `CHANGE_RECORD` it printed `refusing CA-22-01 Sign-in risk medium or high requires MFA: state is enabled and CHANGE_RECORD is not set`, and the renderer on its own refuses `--state enabled` without `--change-record`. That proves the script logic, not the Graph calls, which have not been sent to a tenant.

After a lab deploy, compare the tenant results with the expected output below. These examples use synthetic data.

```bash
az rest --method get --url "https://graph.microsoft.com/v1.0/identity/conditionalAccess/policies" --query "value[?starts_with(displayName,'CA-22')].{name:displayName,state:state}" --output table
```

You should see four policies, all `enabledForReportingButNotEnforced`. In the sign-in logs, the report-only column for a test sign-in with elevated risk shows `reportOnlyInterrupted` for CA-22-01.

## Folder contents

| Path | What it is |
|---|---|
| `config/risk-standard.json` | The standard: response ladder, readiness limits, rollout gate, triage rules and SLAs |
| `config/params.example.json` | Break-glass group, admin role IDs and ring groups, all placeholders |
| `policies/` | Four Conditional Access templates with placeholders |
| `data/` | Synthetic risky users, context, authentication methods, report-only results and a tenant policy export |
| `scripts/policy_lint.py` | Policy checks `RP-01` to `RP-09` |
| `scripts/readiness_check.py` | Self-remediation checks `RD-01` to `RD-05` and ring coverage |
| `scripts/rollout_gate.py` | GO, HOLD or STOP for each policy and ring |
| `scripts/triage.py` | Disposition, response time and reason for each risky user |
| `scripts/render_policies.py` | Fills templates, applies rings, keeps report-only, marks example IDs |
| `scripts/deploy-policies.sh` | Dry run by default, `--apply` calls Graph through `az rest` |
| `scripts/risklib.py` | Shared helpers |
| `scripts/run-sample-checks.sh` | Runs everything on the sample data |
| `queries/` | KQL for risk levels, policy outcomes, report-only by ring, open risky users, detection types, stuck registrations, blocks and dismissals |
| `runbooks/` | Ladder, report-only staging, readiness, support desk, enforcement and weekly review |
| `templates/` | Risky user case record, support desk callback script and policy change record |
| `docs/risk-notes.md` | Gotchas: licence, registration, secure password change, report-only limits |

## Design decisions

| Decision | Reason |
|---|---|
| MFA at medium and high sign-in risk, not block | The user can clear it alone and the risk closes. Blocking turns every false positive into a support call. |
| MFA and secure password change at high user risk | A stolen password stays stolen after one MFA prompt. The change removes the attacker's copy. |
| Admins are blocked at high risk | An admin who can clear their own risk gives an attacker with the password a way through. An analyst clears it. |
| Low risk is logged, not prompted | Low detections are noisy and a prompt on each one trains people to approve anything. |
| Medium user risk goes to triage, not a prompt | It is a small queue a person can read, and it avoids a password change for every odd week. |
| Readiness check before the first ring | A user with no registered method is blocked and needs an admin. Finding them first is cheaper than finding them by phone. |
| Report-only for 14 days per ring, with a gate | Risk detections arrive late and some people sign in rarely. A shorter run misses them. |
| Break-glass excluded from every policy and a gate STOP if it appears | One mistake here is a tenant lockout. The check is automatic so nobody has to remember it. |
| Triage recommends and never acts | Confirming compromise, revoking sessions or disabling an account is a decision with a cost. An analyst approves it. |
| High risk is never dismissed on context alone | A traveller and an attacker can look the same from the logs. Only a verified person can tell them apart. |
| Context file for travel, egress and device enrolment | The desk would look these up by hand. A file makes the same answer repeatable and auditable. |
| Tools read exports, not live APIs | They run anywhere, they are testable on sample data and the export is evidence you can keep. |
| Graph bodies, not Terraform | A handful of policies that change rarely, with the standard file as the source of truth. Project 17 holds the Terraform baseline for the wider policy set. |

## Checklist

- [ ] The tenant has Microsoft Entra ID P2 for every user the policies cover
- [ ] The break-glass group is excluded from every CA-22 policy and a break-glass sign-in was tested this month (`RP-01`)
- [ ] Sign-in risk medium and high require MFA, and user risk high requires MFA with password change (`RP-03`, `RP-04`, `RP-09`)
- [ ] Admins are blocked at high sign-in risk and high user risk (`RP-05`)
- [ ] No policy blocks ordinary users at risk without a way to clear it (`RP-06`)
- [ ] Every ring has at least 14 days of report-only data and a GO from the gate
- [ ] No user in the ring is without an MFA method, and password writeback is on for synced users (`RD-01`, `RD-02`)
- [ ] Admins use the authenticator app or a security key, not SMS or voice (`RD-04`)
- [ ] The support desk has the callback script and an analyst on call for CONFIRM_COMPROMISED and INVESTIGATE
- [ ] Every dismiss and every confirm has a case record
- [ ] Each ring change has a change record with a rollback step to report-only
- [ ] A person other than the author has read the triage and gate output at least once

## Going further

- Hand every CONFIRM_COMPROMISED case to the incident response runbooks (project 38) and write detections for the patterns that repeat (project 24).
- Feed the lint and readiness output into the identity posture assessment (project 25).
- Cover guests and contractors with their own risk policy once their home tenant MFA position is known (projects 18 and 20).
- Move service accounts and app registrations onto managed identities, since they sit outside user risk (project 23).
- Put the application level controls on top of the risk policies with stronger authentication strength for sensitive applications (projects 17 and 18).
- Run the lint, readiness and triage on a schedule and open a ticket for each new HIGH finding.
