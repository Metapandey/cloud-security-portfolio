# 1. Scope and access

Goal: agree what is assessed, who can see the results and what read-only access you need, before anyone collects anything.

1. Fill in `templates/assessment-scope.md`. Name the tenant, the sponsor, the date range, the control domains in scope and anything out of scope (for example, on-premises Active Directory).
2. Ask for a named contact who can answer "why is it set up like this" questions. Findings are much easier to agree when that person sees the evidence early.
3. Request read-only access. The collector needs these Graph scopes and no write scope: `Policy.Read.All`, `Directory.Read.All`, `RoleManagement.Read.Directory`, `RoleManagementPolicy.Read.Directory`, `AuditLog.Read.All`, `AccessReview.Read.All`, `User.Read.All`. Use the Security Reader and Global Reader roles, not an admin role.
4. If the customer will not grant access, ask them to run `scripts/collect-export.ps1` themselves and send the JSON. Treat that file as confidential, because it holds real user names. Store it with the same care as a customer export, and never commit it to a repository.
5. List the break-glass accounts and whether a sign-in alert exists. The collector takes both as inputs because Graph cannot tell them from other accounts.
6. Agree where evidence is stored, who can read it and when it is deleted. Evidence is text and query output. Do not take screenshots.

Done when the scope record is signed off by the sponsor, access is read-only and confirmed to work, and the evidence storage location is agreed.
