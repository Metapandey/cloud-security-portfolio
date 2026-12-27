# 23. Workload identity security

<!-- banner -->
<p align="center"><img src="images/banner.svg" alt="Project 23: Workload identity security. Inventory app registrations and service principals, flag stale secrets and unowned apps, and move workloads to managed identities and federated credentials" width="100%"></p>

A kit for finding and shrinking the risk in non-human identities: the app registrations, service principals and managed identities that scripts, pipelines, integrations and servers use to sign in. It holds a standard, an audit that flags expired and long-lived secrets, unowned apps, stale apps and high privilege permissions, a federated credential checker, a migration planner that picks the right target for each workload and a retire list, a Graph export with a normaliser, a Bicep module for a managed identity with optional federation, two policy templates with a dry-run-first apply script, eight KQL queries, six runbooks, three templates and a note on gotchas.

All names, IDs and data in this folder are placeholders or synthetic. Nothing here comes from a real customer, and the apply script refuses any file that still holds placeholders or example IDs. Terraform and PowerShell are not used. The four Python tools were run on the sample data and their real output is in the Verify section, the JSON files were parsed, the Python files passed `py_compile` and the shell scripts passed `bash -n`. `apply-policy.sh` was run against a stub `az` command that records its calls, so the refusal and send logic was exercised but nothing was sent to a tenant. `export-workload-identities.sh` was syntax checked only, because it needs a signed-in tenant, and its output shape is covered by a small raw example that the normaliser reads. The Bicep compiles in this repository's GitHub Actions, but it has not been deployed. The KQL was not run. Four things were not checked against a live tenant and need confirming in a lab: the `/beta/reports/servicePrincipalSignInActivities` shape, the restriction type names in `policies/app-management-policy.json`, the exact body Graph accepts for the Conditional Access workload identity condition, and the table and operation names in the KQL. Test in a lab tenant before anything reaches production.

## Overview

Every tenant ends up with more workload identities than people. Each app registration is a login that has no MFA, no lockout when someone leaves and often a secret that lives in a pipeline variable for two years. The usual state is a few hundred registrations, no owner recorded for a third of them, secrets that expired and were never removed, secrets that are about to expire and will cause an outage, and a handful with tenant-wide mail or directory write permissions that nobody remembers granting.

This project makes the inventory repeatable and gives each workload a destination. The audit flags nine kinds of problem on app registrations and two on managed identities, with a severity for each. The federation checker reads federated credentials and flags wildcard subjects, unknown issuers, wrong audiences and GitHub subjects that any contributor can reach. The migration planner looks at where each app runs and names the right credential form: a managed identity for an Azure VM or Function App, workload identity federation for AKS, a federated credential for GitHub Actions or Azure DevOps, a certificate for an on-premises server, and "find the owner first" for the apps nobody can place. It ranks the moves into three waves by a score from privilege, expiry, secret lifetime and ownership. It also lists the apps to retire, which are disabled first and deleted after a waiting period.

### At a glance

| | |
|---|---|
| **Scenario** | A tenant has many app registrations and service principals. Some secrets expire without anyone noticing, some apps have no owner, and some hold high privilege permissions. The business wants fewer secrets and a list it can trust. |
| **Use it when** | You need to inventory workload identities, stop surprise expiries, remove unowned and stale apps and move Azure, pipeline and cluster workloads off client secrets. |
| **Look elsewhere when** | You are protecting human sign-ins (projects 17, 18 and 22), cutting standing admin roles (project 19), writing detections and playbooks for a consent attack or a stolen app secret (project 24), assessing the whole identity estate for an audit (project 25), or building the AKS platform that the workload identity runs on (project 02). |
| **You get** | A standard in `config/workload-standard.json`, an audit (`WI-01` to `WI-09`, `MI-01`, `MI-02`), a federation checker (`FC-01` to `FC-05`), a migration and retirement planner, a Graph export with a normaliser, a Bicep module, a Conditional Access template and an app management policy with a dry-run-first apply script, eight KQL queries, six runbooks, three templates and a note on gotchas. |
| **Main tools** | Microsoft Entra ID (app registrations, service principals, managed identities, federated credentials, app management policy, Conditional Access for workload identities), Microsoft Graph through `az rest`, Bicep, KQL in Log Analytics and Sentinel, Python 3, Bash |
| **Effort** | A day to export, tag and audit a lab or small tenant. Two to six weeks to move a production tenant through three waves, mostly waiting on application owners to test the change. |

## Where it is used

- Banking and finance teams that must show an auditor who owns every integration account, that secrets rotate and that privileged applications are known
- Healthcare and legal firms with many small integrations (scanners, mail relays, document tools) that were set up once and never reviewed
- Manufacturing and hospitality groups with older on-premises servers that call Microsoft 365 with a secret stored in a config file
- Education organisations and managed service providers that inherit tenants with hundreds of registrations and no record of who owns what

## My work on this

This folder is a generic rebuild. The real work covered:

- I inventoried app registrations and service principals
- I flagged stale secrets and unowned apps
- I moved apps to managed identities and federated credentials

Not in this folder: any customer tenant, app registration, secret, certificate, owner, sign-in log or permission grant, the real inventory and its counts, and any figures from the engagements. The apps, owners, dates and counts are examples.

## What it builds

- `config/workload-standard.json`, the standard: credential limits, ownership, stale rules, high privilege permissions, allowed federation issuers and the target credential form for each hosting type
- `scripts/audit_workload_identities.py`, which checks app registrations (`WI-01` to `WI-09`) and managed identities (`MI-01`, `MI-02`)
- `scripts/federation_check.py`, which checks federated credentials (`FC-01` to `FC-05`)
- `scripts/migration_plan.py`, which gives each app a target, a wave, a score and an effort, and lists the apps to retire
- `scripts/export-workload-identities.sh` and `scripts/normalise_export.py`, which export from Graph with GET requests only and convert the result into the format the checks read
- `infra/workload-identity.bicep`, a user-assigned managed identity with optional GitHub and AKS federation and an optional Key Vault role
- `policies/CA-23-01-workload-identities-trusted-locations.json` and `policies/app-management-policy.json`, with `scripts/apply-policy.sh` for a dry run and an apply
- Eight KQL queries, six runbooks, three templates and `docs/workload-notes.md`

## Architecture

[![App registrations and Managed identities feed Check ownership. Output and review paths show Migration priorities and Expiring credential.](architecture.svg)](architecture.svg)

**Local exercise** · Run `python walkthrough.py 23` from the [repository root](../../README.md#run-the-local-portfolio). The blue paths carry sample inputs. Green shows the evidence and amber marks the review path.

**Before deployment** · Verify workload cutover before retiring the old identity.

### Reference design


```mermaid
flowchart LR
    TEN[Entra ID tenant] -->|GET only| EXP[export-workload-identities.sh]
    EXP --> NORM[normalise_export.py]
    TAGS[host and approval tags on each app] --> NORM
    NORM --> INV[apps.json inventory]
    STD[workload-standard.json] --> AUD[audit_workload_identities.py]
    STD --> FED[federation_check.py]
    STD --> PLAN[migration_plan.py]
    INV --> AUD
    INV --> FED
    INV --> PLAN
    PLAN --> MI[Managed identity: Bicep module]
    PLAN --> FC[Federated credential: GitHub, DevOps, AKS]
    PLAN --> RET[Retire list]
    GUARD[app management policy and CA-23-01] --> TEN
    LOGS[Service principal sign-in and audit logs] --> KQL[KQL queries]
    KQL -->|drift goes back| STD
```

## Migration flow for one workload

```mermaid
flowchart TD
    A[App registration with a valid credential] --> B{Stale?}
    B -->|yes| R[Retire: ask owner, disable, wait 30 days, delete]
    B -->|no| C{Where does it run?}
    C -->|Azure VM, Function App, App Service| M[Managed identity, narrowest role, drop the secret]
    C -->|AKS| K[Workload identity federation on a user-assigned identity]
    C -->|GitHub Actions or Azure DevOps| F[Federated credential pinned to an environment or branch]
    C -->|On-premises| P[Certificate in a protected store, or Azure Arc managed identity]
    C -->|SaaS vendor| V[Short-lived certificate, rotation owner named]
    C -->|Unknown| U[Find the owner and the host first]
    M --> D[Run one full release, then remove the old secret]
    K --> D
    F --> D
    P --> D
    V --> D
```

## Use

Run the checkers on the sample data first. They need only Python 3:

```bash
./scripts/run-sample-checks.sh
```

That runs the commands below. The audit and the checkers exit 1 because the sample data holds deliberate problems:

```bash
python3 scripts/audit_workload_identities.py config/workload-standard.json data/app-registrations.sample.json --managed-identities data/managed-identities.sample.json --today 2026-12-14
python3 scripts/federation_check.py config/workload-standard.json data/app-registrations.sample.json --today 2026-12-14
python3 scripts/migration_plan.py config/workload-standard.json data/app-registrations.sample.json --today 2026-12-14
python3 scripts/normalise_export.py data/graph-raw-example /tmp/apps.json
```

The sample tenant is made up and "as found": 17 app registrations from a billing API with a two-year secret to a test app that never signed in, six federated credentials of which three are weak, and six managed identities including one with Owner on the subscription.

### Run against a tenant

Read-only first. The export sends GET requests only.

```bash
az login
./scripts/export-workload-identities.sh exports
python3 scripts/normalise_export.py exports exports/apps.json
python3 scripts/audit_workload_identities.py config/workload-standard.json exports/apps.json
```

The signed-in identity needs `Application.Read.All` and `AuditLog.Read.All`, or the Application Administrator and Reports Reader roles. Tag each app registration with `host:<where it runs>` before the audit, or it shows as `unknown`.

### Deploy a managed identity

```bash
az bicep build --file infra/workload-identity.bicep
az deployment group create --resource-group rg-lab --template-file infra/workload-identity.bicep \
  --parameters identityName=id-contoso-lab
```

Production behaviour is the default wherever it cannot break a lab. The module creates only the identity unless you give it a GitHub organisation and repository, an AKS issuer URL or a Key Vault name, and the GitHub subject is always pinned to an environment. The apply script for the two policies does a dry run unless `--apply` is given and refuses a file with placeholders or example IDs. The Conditional Access template starts in report-only, and enforcing it needs `CHANGE_RECORD` in the environment.

<!-- rollout:start -->
### Real-world rollout, step by step

<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project 23: Inventory and classify, Stop the outages and fix ownership, Move to managed identities, Move pipelines and clusters to federation, Retire stale apps, Guardrails and weekly review" width="100%"></p>

#### Step 1. Inventory and classify

Follow `runbooks/01-inventory-and-classify.md`. Export the registrations, tag each app with where it runs and run the audit.

```bash
./scripts/export-workload-identities.sh exports
python3 scripts/normalise_export.py exports exports/apps.json
python3 scripts/audit_workload_identities.py config/workload-standard.json exports/apps.json
```

**Done when:** every app has an owner, a host tag and a credential form, and the first audit is saved as the baseline.

#### Step 2. Stop the outages and fix ownership

Follow `runbooks/02-stop-the-outages-and-fix-ownership.md`. Replace credentials that expire in under 14 days, remove expired ones and give every high privilege app two owners.

```bash
python3 scripts/audit_workload_identities.py config/workload-standard.json exports/apps.json
```

**Done when:** the audit shows no WI-01, no WI-02 and no HIGH WI-04.

#### Step 3. Move to managed identities

Follow `runbooks/03-move-to-managed-identity.md`. Deploy the identity, give it the narrowest role and switch the code to the host identity.

```bash
python3 scripts/migration_plan.py config/workload-standard.json exports/apps.json
az deployment group create --resource-group rg-workload --template-file infra/workload-identity.bicep --parameters @params.json
```

**Done when:** the workload runs a full release on the managed identity and the old secret is gone.

#### Step 4. Move pipelines and clusters to federation

Follow `runbooks/04-move-to-federated-credentials.md`. Pin each subject to an environment or protected branch and remove the secret after the first good run.

```bash
python3 scripts/federation_check.py config/workload-standard.json exports/apps.json
```

**Done when:** the federation check has no findings and no pipeline variable holds a client secret.

#### Step 5. Retire stale apps

Follow `runbooks/05-retire-stale-apps.md`. Disable the service principal first and watch for failed sign-ins before deleting.

```bash
python3 scripts/migration_plan.py config/workload-standard.json exports/apps.json
```

**Done when:** every stale app is deleted or has a written reason and a review date.

#### Step 6. Guardrails and weekly review

Follow `runbooks/06-guardrails-and-weekly-review.md`. Cap new secret lifetimes, add the report-only location policy and run the audit every week.

```bash
./scripts/apply-policy.sh policies/app-management-policy.json
./scripts/apply-policy.sh policies/app-management-policy.json --apply
```

**Done when:** the weekly run takes under an hour and every new HIGH finding has an owner and a date.

<!-- rollout:end -->

## Verify

Run the checks on the sample data. These are the real outputs.

The audit, with the clock fixed to 2026-12-14:

```text
17 app registration(s) read from data/app-registrations.sample.json, clock 2026-12-14
6 managed identit(ies) read from data/managed-identities.sample.json
SEVERITY  CHECK  TARGET                     DETAIL
--------  -----  -------------------------  -------------------------------------------------------------------------------------------------------------
HIGH      MI-01  id-contoso-deploy          Contributor at subscription scope. Use a narrower role on a resource group or resource
HIGH      MI-01  id-contoso-migration       Owner at subscription scope. Use a narrower role on a resource group or resource
HIGH      WI-02  contoso-ci-deploy          secret 'secret' expires in 5 days
HIGH      WI-02  contoso-monitoring-agent   certificate 'cert' expires in 10 days
HIGH      WI-04  contoso-hr-sync            no active owner (no owner recorded), app holds high privilege permissions
HIGH      WI-04  contoso-legacy-reports     no active owner (owner account is disabled), app holds high privilege permissions
HIGH      WI-05  contoso-legacy-reports     last sign-in 287 days ago, high privilege. Disable, then delete
HIGH      WI-05  contoso-test-app           never signed in, created 338 days ago, valid credential. Disable, then delete
HIGH      WI-06  contoso-data-export        application permissions: Sites.FullControl.All
HIGH      WI-06  contoso-finance-recon      application permissions: Files.ReadWrite.All
HIGH      WI-06  contoso-hr-sync            application permissions: Directory.ReadWrite.All, User.ReadWrite.All
HIGH      WI-06  contoso-legacy-reports     application permissions: Mail.ReadWrite
HIGH      WI-06  contoso-mail-relay         application permissions: Mail.Send
MEDIUM    WI-01  contoso-gh-deploy-prod     secret 'secret' expired 228 days ago and is still on the app. Remove it
MEDIUM    WI-01  contoso-legacy-reports     secret 'secret' expired 106 days ago and is still on the app. Remove it
MEDIUM    WI-01  contoso-old-crm-connector  secret 'secret' expired 127 days ago and is still on the app. Remove it
MEDIUM    WI-02  contoso-data-export        secret 'secret' expires in 16 days
MEDIUM    WI-02  contoso-test-app           secret 'secret' expires in 27 days
MEDIUM    WI-03  contoso-billing-api        secret 'secret' lives 730 days, standard 180
MEDIUM    WI-03  contoso-legacy-reports     secret 'secret' lives 365 days, standard 180
MEDIUM    WI-03  contoso-test-app           secret 'secret' lives 365 days, standard 180
MEDIUM    WI-04  contoso-test-app           no active owner (no owner recorded)
MEDIUM    WI-05  contoso-old-crm-connector  last sign-in 166 days ago, no valid credential. Disable, then delete
MEDIUM    WI-07  contoso-mail-relay         sign-in audience AzureADMultipleOrgs with no recorded approval
MEDIUM    WI-08  contoso-aks-orders         1 secret(s) on an app hosted on aks. Target: workload identity federation on a user-assigned managed identity
MEDIUM    WI-08  contoso-billing-api        1 secret(s) on an app hosted on azure-functions. Target: system-assigned managed identity
MEDIUM    WI-08  contoso-ci-deploy          1 secret(s) on an app hosted on github-actions. Target: federated credential, no secret
MEDIUM    WI-08  contoso-data-export        1 secret(s) on an app hosted on azure-vm. Target: managed identity (user-assigned if several VMs share it)
MEDIUM    WI-08  contoso-teams-bot          2 secret(s) on an app hosted on azure-functions. Target: system-assigned managed identity
LOW       MI-02  id-contoso-old-batch       no role assignment and no sign-in in the last 90 days. Delete it
LOW       WI-04  contoso-billing-api        1 active owner, standard 2
LOW       WI-04  contoso-partner-portal     1 active owner, standard 2
LOW       WI-09  contoso-teams-bot          3 credentials, standard 2

33 finding(s): 13 high, 16 medium, 4 low
```

The federated credential check:

```text
6 federated credential(s) read from data/app-registrations.sample.json
SEVERITY  CHECK  TARGET                                  DETAIL
--------  -----  --------------------------------------  ------------------------------------------------------------------------------------------------------------------------------------
HIGH      FC-01  contoso-gh-deploy-dev / dev-any-branch  subject 'repo:contoso/*:ref:refs/heads/main' is empty or holds a wildcard, so more workloads than intended can get a token
HIGH      FC-02  contoso-partner-portal / partner-idp    issuer https://sts.example-idp.test/ is not on the allowed list
HIGH      FC-04  contoso-gh-deploy-prod / pr-build       subject 'repo:contoso/platform:pull_request' is a pull request or a whole repository. Pin it to an environment or a protected branch
MEDIUM    FC-03  contoso-gh-deploy-dev / dev-any-branch  audiences ['api://contoso'], standard [api://AzureADTokenExchange]
MEDIUM    FC-05  contoso-ci-deploy                       valid secret still present next to a federated credential

5 finding(s): 3 high, 2 medium
```

The migration and retirement plan:

```text
17 app registration(s), clock 2026-12-14

MOVE OFF SECRETS
WAVE  SCORE  APP                       HOSTED ON        TARGET                                                                                  EFFORT  WHY
----  -----  ------------------------  ---------------  --------------------------------------------------------------------------------------  ------  -----------------------------------
1     75     contoso-data-export       azure-vm         managed identity (user-assigned if several VMs share it)                                small   high privilege, expired or expiring
1     60     contoso-hr-sync           on-premises      certificate in a protected store (managed identity if the server is Azure Arc-enabled)  medium  high privilege, no owner
2     50     contoso-finance-recon     on-premises      certificate in a protected store (managed identity if the server is Azure Arc-enabled)  medium  high privilege
2     35     contoso-ci-deploy         github-actions   federated credential, no secret                                                         small   expired or expiring
2     35     contoso-monitoring-agent  azure-vm         managed identity (user-assigned if several VMs share it)                                small   expired or expiring
3     25     contoso-billing-api       azure-functions  system-assigned managed identity                                                        small   long secret
3     10     contoso-aks-orders        aks              workload identity federation on a user-assigned managed identity                        medium  -
3     10     contoso-teams-bot         azure-functions  system-assigned managed identity                                                        small   -

RETIRE
APP                        LAST SIGN-IN  ACTION
-------------------------  ------------  ---------------------------------
contoso-legacy-reports     2026-03-02    disable now, delete after 30 days
contoso-old-crm-connector  2026-07-01    disable now, delete after 30 days
contoso-test-app           never         disable now, delete after 30 days

8 to move (wave 1: 2, wave 2: 3, wave 3: 3), 3 to retire
```

The normaliser turns a raw Graph export into the audit format. The raw example has three apps. The first has no owner and Directory.ReadWrite.All, the second is a pipeline app with only a federated credential (so it is clean), and the third is an untagged multi-tenant app with an expired secret and a disabled owner:

```text
3 app registration(s) written to apps.json
3 app registration(s) read from apps.json, clock 2026-12-14
SEVERITY  CHECK  TARGET                    DETAIL
--------  -----  ------------------------  --------------------------------------------------------------------------------
HIGH      WI-04  contoso-example-sync      no active owner (no owner recorded), app holds high privilege permissions
HIGH      WI-06  contoso-example-sync      application permissions: Directory.ReadWrite.All
MEDIUM    WI-01  contoso-example-untagged  secret '00000000' expired 288 days ago and is still on the app. Remove it
MEDIUM    WI-03  contoso-example-sync      secret 'sync-secret' lives 365 days, standard 180
MEDIUM    WI-03  contoso-example-untagged  secret '00000000' lives 181 days, standard 180
MEDIUM    WI-04  contoso-example-untagged  no active owner (owner account is disabled)
MEDIUM    WI-05  contoso-example-untagged  never signed in, created 469 days ago, no valid credential. Disable, then delete
MEDIUM    WI-07  contoso-example-untagged  sign-in audience AzureADMultipleOrgs with no recorded approval

8 finding(s): 2 high, 6 medium
```

The apply script, dry run and refusal:

```text
dry run: would patch app-management-policy.json to https://graph.microsoft.com/v1.0/policies/defaultAppManagementPolicy
refusing: CA-23-01-workload-identities-trusted-locations.json still holds {{placeholders}}. Fill them in a copy first.
```

Every row has a reason. The billing API holds a two-year secret on an Azure Function App, so it gets `WI-03` and `WI-08`. The CI deploy app has a secret that ends in five days, and the monitoring agent's certificate ends in ten, so both are HIGH `WI-02`, because both would stop a job. Two apps hold high privilege permissions with nobody to ask: the HR sync has no owner and the legacy reports app has an owner whose account is disabled. The legacy reports app also has not signed in for 287 days, so it is a retire candidate with Mail.ReadWrite still granted. In the federation check the dev pipeline subject has a wildcard and the wrong audience, the partner portal trusts an issuer that is not on the list, and the production repository has a pull request subject next to its good environment subject. The CI deploy app has a federated credential in place and still carries a valid secret, which `FC-05` flags for removal after cutover. In the plan, the data export app scores highest because it is on an Azure VM, holds `Sites.FullControl.All` and has a secret that ends in 16 days. The three retire rows are disabled first and deleted after 30 days. The managed identity with Owner on the subscription is `MI-01`, and the empty identity with no sign-in is `MI-02`.

Next, the apply path. It was run against a stub `az` that logs each call. With a copy that had the placeholders filled in, a dry run printed the POST it would make, and `--apply` made one `az rest --method post` call to the Conditional Access endpoint with the file as the body. The same policy with `state` set to `enabled` and no `CHANGE_RECORD` printed `refusing: state is enabled and CHANGE_RECORD is not set` and exited 1. That proves the script logic, not the Graph calls, which have not been sent to a tenant.

After a lab deploy of the Bicep module, compare the tenant results with the expected output below. These examples use synthetic data.

```bash
az identity show --resource-group rg-lab --name id-contoso-lab --query "{name:name, clientId:clientId}" --output table
az identity federated-credential list --resource-group rg-lab --identity-name id-contoso-lab --output table
```

You should see the identity and, only if you gave a GitHub organisation, one federated credential named `github-prod` with the subject `repo:<org>/<repo>:environment:prod`.

## Folder contents

| Path | What it is |
|---|---|
| `config/workload-standard.json` | The standard: limits, high privilege list, allowed issuers, target by hosting type, migration scoring |
| `data/` | Synthetic app registrations, managed identities and a small raw Graph example |
| `scripts/audit_workload_identities.py` | Checks `WI-01` to `WI-09` and `MI-01`, `MI-02` |
| `scripts/federation_check.py` | Checks `FC-01` to `FC-05` |
| `scripts/migration_plan.py` | Target, wave, score and effort for each app, plus the retire list |
| `scripts/export-workload-identities.sh` | Read-only Graph export through `az rest` |
| `scripts/normalise_export.py` | Raw Graph export to the audit format |
| `scripts/apply-policy.sh` | Dry run by default, sends one policy file with `--apply` |
| `scripts/workloadlib.py` | Shared helpers |
| `scripts/run-sample-checks.sh` | Runs everything on the sample data |
| `infra/` | Bicep module and an example parameter file |
| `policies/` | Conditional Access template for workload identities and an app management policy |
| `queries/` | KQL for sign-ins by app, new IPs, failures, managed identities, credential changes, permission grants, owner changes and unused apps |
| `runbooks/` | Inventory, outages and ownership, managed identity, federation, retirement and weekly review |
| `templates/` | Register entry, app retirement record and credential exception |
| `docs/workload-notes.md` | Gotchas: subjects, owners, stale guesses, beta reports, licences |

## Design decisions

| Decision | Reason |
|---|---|
| Target form comes from where the workload runs | The right answer for a VM, a pipeline and a vendor app differs, and a single rule such as "use certificates" is wrong for two of the three. |
| A managed identity is the first choice on Azure | There is no credential to steal, rotate or leak. Everything else is a fallback. |
| Federation subject pinned to an environment or protected branch | The subject decides who can ask for a token. A repository or pull request subject lets any contributor in. |
| Secrets capped at 180 days, certificates at 365 | Long enough to be rotated by a person on a calendar, short enough that a leaked one dies. Change the numbers in the standard. |
| Two active owners, and a disabled owner counts as none | One owner leaves and the app becomes an orphan with credentials. |
| Expiry inside 14 days is HIGH | It is an outage, and outages are how teams learn to extend lifetimes instead of fixing rotation. |
| Disable, wait, then delete | A job that runs once a quarter looks stale. Disabling shows the dependency as a failed sign-in and is reversible. |
| Host and approval come from tags | Graph does not know where an app runs. A tag is cheap, visible in the portal and survives an export. |
| The normaliser takes the latest sign-in date anywhere in the record | The sign-in activity report is in beta, and this keeps the tool working if field names move. |
| Tools read exports, not live APIs | They run anywhere, are testable on sample data and the export is evidence you can keep. |
| Policies are Graph bodies with a dry-run script, not Terraform | Two policies that change rarely, with the standard file as the source of truth. The Bicep module covers the part that is repeated for every workload. |
| Conditional Access is report-only first and optional | It needs extra licences, covers single-tenant service principals only and can stop a production job. Report-only shows the effect without the outage. |

## Checklist

- [ ] Every app registration has a host tag, two active owners and a purpose in the register (`WI-04`)
- [ ] No expired credential is left on any app (`WI-01`) and nothing expires within 30 days without a dated plan (`WI-02`)
- [ ] No secret outlives the standard without a signed exception (`WI-03`)
- [ ] High privilege application permissions are listed, justified and owned (`WI-06`)
- [ ] Multi-tenant apps have a recorded approval (`WI-07`)
- [ ] Azure-hosted workloads use managed identities, and pipelines and clusters use federation, with no secret left beside them (`WI-08`, `FC-05`)
- [ ] Federated subjects are pinned to an environment or protected branch, with the standard audience and issuers (`FC-01` to `FC-04`)
- [ ] No managed identity has Owner or Contributor at subscription scope (`MI-01`)
- [ ] Stale apps are disabled, then deleted after the waiting period, with a record
- [ ] The app management policy is in place and the weekly audit is scheduled
- [ ] A person other than the author has read the audit and the plan at least once

## Going further

- Write detections for the patterns the KQL shows, such as a credential added by a non-owner or a new IP for a known workload, and turn them into playbooks (project 24).
- Feed the audit output into the identity posture assessment (project 25).
- Put the identity module into the landing zone so every new workload subscription starts with the right pattern (project 04) and into the pipeline templates (projects 10 and 12).
- Restrict application permissions for mail and files with Exchange application access policies and SharePoint selected-site permissions, so `Mail.Send` and `Sites.FullControl.All` stop meaning "everything".
- Use the AKS platform (project 02) to run the workload identity federation pattern for clusters.
- Run the audit on a schedule and open a ticket for each new HIGH finding.

Related lab [A01 Zero Trust AI gateway](../../labs#a01)
