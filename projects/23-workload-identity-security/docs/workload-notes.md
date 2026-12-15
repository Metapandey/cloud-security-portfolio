# Notes and gotchas

Things that go wrong with workload identities in practice. Confirm each one in a lab tenant, because Microsoft changes names and limits.

- **Three kinds of workload identity.** App registrations and their service principals, managed identities, and service principals for third-party apps. Each holds credentials differently, and the audit scripts treat them separately.
- **A managed identity holds no credential to steal.** That is why it is the first choice on Azure. It also cannot be used from outside Azure, so on-premises servers need Azure Arc, a certificate or federation.
- **Federated credentials need a tight subject.** The subject decides which workload can ask for a token. A wildcard or a whole repository lets any workflow in scope in. GitHub pull request subjects let anyone who can open a pull request ask for a token.
- **Federated credentials on one identity are written one at a time.** The Bicep module orders them with `dependsOn` for that reason.
- **Two owners, always.** An app with one owner who leaves becomes an orphan with credentials. The check asks for two active owners.
- **Disabled owners count as no owner.** The export includes `accountEnabled` so a disabled owner does not hide a missing one.
- **"Stale" is a guess.** A job that runs once a quarter looks stale for 90 days. Ask before you disable, and disable before you delete.
- **Sign-in activity is a beta report.** The export uses `/beta/reports/servicePrincipalSignInActivities`, which can change. The normaliser takes the latest `lastSignInDateTime` found in each record, so it keeps working if the field names move.
- **Application permissions are tenant-wide.** `Mail.Send` as an application permission can send as anyone unless it is limited with an application access policy in Exchange Online. Delegated permissions act as the signed-in user.
- **App management policy only affects new credentials after its date.** It stops new long-lived secrets. It does not fix the old ones.
- **Conditional Access for workload identities has limits.** It needs Workload ID Premium licences, covers single-tenant service principals and does not cover managed identities.
- **Column and operation names in KQL.** The queries use `AADServicePrincipalSignInLogs`, `AADManagedIdentitySignInLogs` and `AuditLogs` with the operation names shown. They were not run. Check that the diagnostic settings send those tables to your workspace.
