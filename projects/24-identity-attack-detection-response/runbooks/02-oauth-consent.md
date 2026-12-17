# 2. Suspicious OAuth consent (ID-02)

Goal: find out whether a consent gave an unknown app access to mail or files, and remove it fast if it did.

1. Read the incident: user, app name, app ID, scopes and whether it was admin consent. Admin consent applies to every user, so it is escalated.
2. Run `queries/T-02-app-consent-blast-radius.kql` with the app ID. This lists everyone who consented and shows the raw properties, which is also how you confirm the property names the rule reads.
3. Look the app up in the tenant: publisher, whether it is verified, reply URLs, when it was created and who owns it. An app created a few days ago by an unknown publisher that asks for `Mail.Send` is the textbook case.
4. Check what the app did. Search the audit and mailbox logs for the app ID and the consenting users after the consent time.
5. If the app is not wanted, ask for approval to run `disable-service-principal` first. Disabling stops new tokens and is easy to undo. Then `remove-consent-grant`, then `revoke-sessions` for each user who consented.
6. If the app is wanted, add it to the `ApprovedApps` watchlist with an owner and a reason, and write down which scopes were accepted.
7. Close the loop: if users can consent to apps at all, review the user consent setting and the admin consent workflow. Record the decision on the incident.

Done when the app is disabled or approved with an owner, every consenting user has fresh sessions, and the consent setting has been looked at.
