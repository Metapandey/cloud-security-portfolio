# Cloud and Security Portfolio

<p align="center"><img src="docs/images/hero.svg" alt="Cloud and Security Portfolio: reference builds for Azure, identity, Microsoft 365, security operations, networking and AI security" width="100%"></p>

Reference builds for the cloud, identity, Microsoft 365, security, network and AI security work I do as a cloud solutions architect. Each folder under `projects/` is one project. It explains the problem, when the pattern fits and when it does not, and gives working code, queries and runbooks to put it in place.

## Industry labs and tracker

Explore [24 tested decision labs](labs) for AI and cloud FinOps, banking, law, privacy, incident response and AI governance. These offline simulations extend the numbered builds. See the [project tracker](#projects) for separate cloud implementation status.

## Who this is for

- **Hiring managers and architects** who want to see how I approach a design: the trade-offs, the controls and how I prove it works.
- **Engineers** who need a starting point for the same problem. Every project can be deployed in a lab subscription and adapted.
- **Customers and auditors** who want to understand what a control does and what evidence it produces.

## How each project is laid out

Every project README follows the same order, so you can skim any of them in two minutes:

| Section | What it answers |
|---|---|
| Overview and **At a glance** | What problem this solves, the scenario, when to use it, when to look elsewhere, what you get and how long it takes |
| Where it is used | Real sectors and situations where the pattern applies |
| My work on this | What I did on the real engagements, and what this folder leaves out |
| What it builds | The resources, scripts and documents in the folder |
| Architecture | Mermaid diagrams of the design and the key flow |
| Deploy and Verify | Commands to stand it up and prove it works, with the expected output |
| Real-world rollout | A step-by-step picture of taking the project from this repo to production, with the command and a "done when" check for each step |
| Design decisions | Why each choice was made, so you can change it with eyes open |
| Checklist and Going further | What to confirm before production, and the next steps |

## How to use a project

<p align="center"><img src="docs/images/how-to-use.svg" alt="How to use any project: read At a glance, run the local checks, add your values, deploy to a lab, go to production" width="100%"></p>

1. Read **At a glance**. If the "Look elsewhere when" row describes your case, stop there and follow the pointer.
2. Run the local checks first (Python scripts with the sample data). They run anywhere with Python 3 and show what the project expects as input.
3. Replace every placeholder (all-zero GUIDs, `contoso` names, sample CSV and JSON) with your own values.
4. Deploy to a lab subscription with the commands in **Deploy**, then run **Verify**.
5. Work through the **Checklist** before anything goes near production.

## Terraform workflow

Every project that deploys infrastructure has a Terraform root module (16 stacks across Azure, Microsoft Entra ID, AWS and Google Cloud), and one set of GitHub Actions workflows covers them all:

| Workflow | What it does |
|---|---|
| `terraform-ci` | On every pull request and push: `terraform fmt`, `init` and `validate` for each stack a change touches, TFLint and Checkov reports, and repo checks |
| `terraform-deploy` | Run by hand for one stack: OIDC login, remote state, plan, policy gate from project 11, then apply of the saved plan after a reviewer approves |
| `terraform-drift` | Weekly refresh-only plan for deployed stacks, ranked by risk and raised as an issue, never fixed automatically |

Set up, stack list and design decisions: [docs/terraform-workflow.md](docs/terraform-workflow.md).

## Start from your problem

| If you need to... | Start with |
|---|---|
| Manage many customer tenants securely | [01](projects/01-multi-tenant-onboarding-lighthouse), then [04](projects/04-secure-azure-landing-zones) |
| Give a new subscription guardrails before workloads land | [04](projects/04-secure-azure-landing-zones) |
| Host containers for several teams or customers | [02](projects/02-aks-platform) |
| Build governed analytics on Azure | [03](projects/03-lakehouse-data-platform) |
| Move servers to Azure in planned waves | [05](projects/05-migration-dr-programme) |
| Recover in a second cloud | [06](projects/06-cross-cloud-dr-aws) |
| Connect Azure, AWS, Google Cloud and on-premises privately | [07](projects/07-multicloud-hybrid-networking) |
| Prove backups cover everything and restores work | [08](projects/08-backup-and-dr) |
| Give 100+ users a secure desktop from any device | [09](projects/09-avd-100-users) |
| Deploy the same baseline for many customers from code | [10](projects/10-iac-automation) |
| Stop insecure Terraform changes and catch portal drift | [11](projects/11-terraform-policy-drift), on top of [10](projects/10-iac-automation) |
| Ship applications safely and page only when users are hurt | [12](projects/12-cicd-sre-platform) |
| Find out why the cloud bill keeps growing and cut it for every customer | [13](projects/13-cost-and-finops-programme) |
| Replace old Windows Server domain controllers without breaking sign-in, DNS or DHCP | [14](projects/14-domain-controller-migration) |
| Move old SQL Server, file servers and Linux servers onto supported platforms without breaking clients | [15](projects/15-legacy-platform-modernisation) |
| Lock down a Google Cloud project: no public access, no open admin ports, no shared keys, and guardrails that do not break live traffic | [16](projects/16-google-cloud-security) |
| Put one identity model over admins, staff, guests and unmanaged devices, and turn it on without locking anyone out | [17](projects/17-zero-trust-identity) |
| Turn on a country block, admin MFA and contractor rules ring by ring, and cut standing admin roles, without locking out admins or contractors | [18](projects/18-conditional-access-privileged-access) |
| Turn standing admin access into eligible roles with approval, short windows and reviews, across Entra ID, Azure and Microsoft 365 | [19](projects/19-privileged-access-pim) |
| Give new starters the right access on day one, take the old team's access away after a move, and cut off leavers, contractors and guests on time | [20](projects/20-identity-lifecycle-governance) |
| Put an application behind Entra ID sign-in with SAML or OIDC and SCIM, limit what partner guests can reach, and move relying parties off AD FS in waves | [21](projects/21-sso-app-integration) |
| Answer risky sign-ins in proportion: MFA for odd sign-ins, a password change for stolen accounts, blocks for admins, and a clear path for the support desk to clear false alarms | [22](projects/22-risk-based-signin-protection) |
| Find every app registration and service principal, fix expiring secrets and unowned apps, and move workloads onto managed identities and federated credentials so no secret is left to leak | [23](projects/23-workload-identity-security) |
| Detect a password spray, a risky app consent, a quiet admin role grant or a taken-over mailbox, and respond without any disruptive step running before an analyst approves it | [24](projects/24-identity-attack-detection-response) |
| Find out how safe the identity setup really is: score Conditional Access, MFA, admin roles, reviews and guests with evidence, and get a ranked list of fixes | [25](projects/25-identity-posture-assessment) |
| Set one security baseline for mail, sharing, Teams and audit logging across a Microsoft 365 tenant, roll it out without breaking users, and keep every exception owned and time-limited | [26](projects/26-m365-security-baseline) |
| Give the tenant one small scale of sensitivity labels that people can choose from, publish it ring by ring, test it before users see it, and keep every exception owned and time-limited | [27](projects/27-sensitivity-labels) |
| Stop card numbers, customer records and patient details leaving by mail, chat or shared links, set how long mail and chat are kept, and rank the sites that more people can reach than should | [28](projects/28-purview-dlp-retention-oversharing) |
| Find out what Copilot can already reach before you license it: rank sites, OneDrive and teams by oversharing, hide the worst in two days, fix the rest in waves, and test what it should and should not surface | [29](projects/29-copilot-oversharing-reduction) |
| Give healthcare staff Microsoft 365 Copilot while patient data stays out of it, with tested rules and a gate between groups | [30](projects/30-hipaa-copilot-rollout) |
| Decide if an AI agent is safe to release, and stop it from leaking, paying or deleting when it is tricked | [46](projects/46-ai-agent-threat-modeling) |

New projects are added to this table as they are published.

## About these builds

The images in this repo are generated SVG files, not screenshots. `python3 docs/visuals/build_visuals.py --readmes` rebuilds them from `docs/visuals/specs/` and the status table, and refreshes each project's real-world rollout section.

Everything here is a generic reference implementation. It uses placeholder IDs, synthetic data and lab-style examples. It contains no client names, tenant IDs, IP ranges, screenshots or configuration taken from real engagements. Replace every placeholder before you deploy anything.

Each README states what was validated. Python, JSON, YAML and shell scripts are checked or run where possible, and every Terraform stack passes `terraform fmt` and `terraform validate` in CI. Nothing has been planned or applied against a real subscription. Where a compiler or cloud CLI was not available in the build environment (Bicep, PowerShell, KQL against a live workspace), the README says so, and the first step is to run `az bicep build` or the equivalent in your own environment.

## Projects

<p align="center"><img src="docs/images/portfolio-map.svg" alt="Portfolio map of all 52 projects by domain, showing which are published" width="100%"></p>

[24 industry labs](labs) are complete as local simulations. Full cloud projects retain their own status below.

Status: done = published in this repo, next = in progress, todo = not started, later = planned but not yet scheduled.

### Cloud architecture, platforms and delivery

| # | Project | Status |
|---|---|---|
| 01 | [Multi-tenant onboarding with Azure Lighthouse](projects/01-multi-tenant-onboarding-lighthouse) | done |
| 02 | [AKS platform for customer workloads](projects/02-aks-platform) | done |
| 03 | [Lakehouse data platform](projects/03-lakehouse-data-platform) | done |
| 04 | [Secure Azure landing zones](projects/04-secure-azure-landing-zones) | done |
| 05 | [Migration and disaster recovery programme](projects/05-migration-dr-programme) | done |
| 06 | [Cross-cloud disaster recovery and migrations](projects/06-cross-cloud-dr-aws) | done |
| 07 | [Multi-cloud hybrid networking](projects/07-multicloud-hybrid-networking) | done |
| 08 | [Backup and disaster recovery](projects/08-backup-and-dr) | done |
| 09 | [Azure Virtual Desktop for 100+ users](projects/09-avd-100-users) | done |
| 10 | [Infrastructure as code automation](projects/10-iac-automation) | done |
| 11 | [Terraform policy and drift control](projects/11-terraform-policy-drift) | done |
| 12 | [CI/CD and SRE platform](projects/12-cicd-sre-platform) | done |
| 13 | [Cost and FinOps programme](projects/13-cost-and-finops-programme) | done |
| 14 | [Domain controller migration](projects/14-domain-controller-migration) | done |
| 15 | [Legacy platform modernisation](projects/15-legacy-platform-modernisation) | done |
| 16 | [Google Cloud security](projects/16-google-cloud-security) | done |

### Identity and access

| # | Project | Status |
|---|---|---|
| 17 | [Zero Trust identity architecture](projects/17-zero-trust-identity) | done |
| 18 | [Conditional Access and privileged access](projects/18-conditional-access-privileged-access) | done |
| 19 | [Privileged access with PIM](projects/19-privileged-access-pim) | done |
| 20 | [Identity lifecycle and governance](projects/20-identity-lifecycle-governance) | done |
| 21 | [SSO and application integration](projects/21-sso-app-integration) | done |
| 22 | [Risk-based sign-in protection](projects/22-risk-based-signin-protection) | done |
| 23 | [Workload identity security](projects/23-workload-identity-security) | done |
| 24 | [Identity attack detection and response](projects/24-identity-attack-detection-response) | done |
| 25 | [Identity posture assessment](projects/25-identity-posture-assessment) | done |

### Microsoft 365, Purview and endpoint

| # | Project | Status |
|---|---|---|
| 26 | [Microsoft 365 security baseline](projects/26-m365-security-baseline) | done |
| 27 | [Classification and sensitivity labels](projects/27-sensitivity-labels) | done |
| 28 | [Purview DLP, retention and oversharing reduction](projects/28-purview-dlp-retention-oversharing) | done |
| 29 | [Copilot data security and oversharing reduction](projects/29-copilot-oversharing-reduction) | done |
| 30 | [HIPAA-aligned Copilot rollout](projects/30-hipaa-copilot-rollout) | done |
| 31 | Tenant and mail migration | next |
| 32 | Intune and endpoint management | todo |

### Security architecture and operations

| # | Project | Status |
|---|---|---|
| 33 | Cloud security architecture | todo |
| 34 | Threat hunting and detection engineering | todo |
| 35 | Vulnerability management | todo |
| 36 | CSPM and container security | todo |
| 37 | Audit and compliance evidence | todo |
| 38 | End-to-end security incident response | todo |
| 39 | Post-breach response and Zero Trust rebuild | todo |

### Network and network security

| # | Project | Status |
|---|---|---|
| 40 | ExpressRoute and multi-vendor firewalls | todo |
| 41 | Firewall and IDPS operations | todo |
| 42 | Zero Trust network access | todo |
| 43 | AVD network security and resilience | todo |

### AI engineering and AI security

| # | Project | Status |
|---|---|---|
| 44 | AI governance and workload security | todo |
| 45 | AI governance and adoption | todo |
| 46 | [AI agent threat modeling](projects/46-ai-agent-threat-modeling) | done |
| 47 | AI security monitoring and incident response | todo |
| 48 | LLM evaluation and guardrails | todo |
| 49 | AI workload network security | todo |
| 50 | Azure OpenAI and AI Foundry applications | todo |
| 51 | RAG and agent applications | todo |
| 52 | Permission-aware MCP search agent (generic pattern) | todo |

### Planned additions: hands-on Azure builds

Smaller end-to-end builds of popular cloud portfolio projects, done the Azure way. They are lab builds, not client engagements, so their READMEs will say so instead of a "My work on this" list from real projects.

| # | Project | Azure services | Status |
|---|---|---|---|
| 53 | Three-tier web app with containers, Terraform and CI/CD | VNet, Application Gateway, Container Apps, Azure Database for PostgreSQL, GitHub Actions | later |
| 54 | Cloud security misconfiguration detector | Activity Log, Event Grid, Azure Functions or Logic Apps, email with an `az` rollback command when an NSG opens port 22 | later |
| 55 | Serverless checkout fraud and anomaly detector | API Management, Azure Functions, Cosmos DB, Azure OpenAI | later |
| 56 | Cost and unused resource scanner | Timer-triggered Azure Function, Resource Graph for unattached disks and idle public IPs, Cost Management | later |
| 57 | VNet and RBAC troubleshooting lab with write-up | Broken network and permission scenarios, Network Watcher, root cause summaries | later |
| 58 | Static resume website | Storage static website, Front Door, custom domain and HTTPS | later |
| 59 | WordPress on a VM, or a basic PDF chatbot | Starter builds, kept as a baseline to compare the larger projects against | later |

