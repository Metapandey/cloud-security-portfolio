# Notes and gotchas

Things that go wrong with identity detections in practice. Confirm each one in a lab workspace, because Microsoft changes table columns and operation names.

- **Query period caps the baseline.** A Sentinel scheduled rule can look back at most 14 days, so ID-04 uses a 14 day baseline. For a longer one, summarise country history into a watchlist or a custom table on a schedule.
- **ID-04 skips users with little history.** A user with fewer than `minBaseline` successful sign-ins has no baseline and cannot trigger it. In the sample data one sprayed user is in that position, and the ID-01 alert is what catches her.
- **A spread out spray is not caught.** ID-01 groups by one IP address and uses tumbling windows. A spray from many addresses, or one split across a window boundary, can stay under the threshold. Add a second rule grouped by user agent or ASN if you see that.
- **Interactive sign-ins only.** ID-01 reads `SigninLogs`. Attacks through legacy protocols or token requests show in `AADNonInteractiveUserSignInLogs`, which you can union in if the data is connected.
- **Consent audit property names.** ID-02 reads `ConsentAction.Permissions`, `ConsentContext.IsAdminConsent` and `TargetId.ServicePrincipalNames` from the audit record. Run `queries/T-02-app-consent-blast-radius.kql` and compare before you trust the rule.
- **Match approved apps by application ID.** Anyone can register an app with an approved name. The watchlist key is the ID, not the name.
- **PIM operation names.** ID-03 depends on the exact names Entra ID writes for permanent, eligible and activation assignments. Check them in your tenant.
- **IdentityInfo needs UEBA.** Account age and user type come from that table. Without it, ID-03 cannot escalate on new accounts or guests.
- **Break-glass accounts will alert.** They are excluded from automatic response, not from detection. A sign-in or a failure on them is worth a look every time.
- **A sign-in alone is not a compromise.** Travellers and VPNs change country. ID-04 needs a follow-on action, and Entra ID Protection (project 22) covers the risk score side.
- **Approval age.** A 240 minute limit is short on purpose. If the approver is slow, ask again rather than extend it.
- **The local detector reads flat data.** `data/*.sample.json` holds the columns the KQL produces after parsing the raw tables. It tests the logic, not the parsing.
