# Notes and gotchas

Things that go wrong when Copilot meets years of shared folders. Each point marked (docs) was checked against Microsoft documentation in December 2026. Confirm all of them in your own tenant, because this area changes often.

- **Copilot opens nothing new, it finds everything old.** It works with the rights of the person who asks (docs). A folder shared with everyone three years ago is now one question away. That is why the ranking in this kit looks at who can reach a site before it looks at what is in it.
- **Restricted Content Discovery hides, it does not protect.** It keeps a SharePoint site out of organisation-wide search and Copilot answers, and it leaves the permissions as they are (docs). Microsoft describes it as a temporary control while owners review access. This kit uses it only as wave W0.
- **It does not work on OneDrive** (docs). For OneDrive the plan removes the Anyone links first, which is the quick win that is possible there.
- **A person can still get a file they own or opened recently** (docs). Probe C-14 shows it: the intern opened the salary file last week, and the model lets it through while the site is hidden. The fix, not the hide, closes that case.
- **It also removes AI entry points on the hidden site** (docs): the Copilot button and the AI actions in the menus. Tell the owners, or the first call to the help desk will be about that.
- **Large sites take time.** For a site with more than 500,000 items the change can take more than a week to show everywhere (docs). A probe that leaks one hour after you turned the hide on is not yet a failure.
- **The reports need a licence and a role.** The data access governance reports need SharePoint Advanced Management and the SharePoint Advanced Management Administrator role (docs). Plan for that before the first workshop.
- **One report, two groups.** "Everyone except external users" and "Everyone" are different groups, and the report has one entity name for each (docs). Run both.
- **A label with encryption is two controls in one.** Copilot needs the VIEW and EXTRACT rights to use encrypted content (docs). Highly Confidential in this kit gives broad staff no EXTRACT right, so Copilot leaves the file out. Project 30 builds the pair in full.
- **Labels do not fix access.** Probe C-08 is a file that auto-labelling does not detect. It stays unlabelled, and the access fix is what keeps the intern out. Do both.
- **Department-wide is still wide.** Probe C-09 is a discount file that every sales rep can open, and Copilot answers it for a junior rep. The cleanup cannot see need-to-know inside a department. The workaround is a smaller library with its own group, and an owner who agrees to it.
- **Strict labels have a price.** Probe C-10 is the executive assistant who now cannot use Copilot on the board minutes. That is a decision, not a bug, and it goes on the known gap list with an owner.
- **A fixed site drifts.** Owners create new links the week after the cleanup. Query Q-03 is the monthly check for it.
- **Scores are a reason to look.** The weights are an opinion written in `config/oversharing-standard.json`. A site that is open on purpose should carry the Public label, and then it is not scored.

## Where each Microsoft feature fits

| Need | Feature | What this kit does with it |
|---|---|---|
| See who can reach what | Data access governance reports | Fills the inventory columns (runbook 01) |
| Hide a SharePoint site quickly | Restricted Content Discovery | Wave W0, with `apply-interim-controls.ps1` |
| Enforce who may open a site | Restricted Access Control | Named in the plan as a fix for sites that must stay closed, not scripted here |
| Keep sensitive files out of Copilot | Labels with encryption, and DLP for Copilot | Modelled in the probes, built in project 30 |
| See what Copilot used | Copilot audit records, Sentinel connector | Queries Q-01, Q-02 and Q-04 |
| Allow only a short list of sites | Restricted SharePoint Search | Not used. Microsoft treats it as the older approach. Use it only when you cannot do the work above in time. |
