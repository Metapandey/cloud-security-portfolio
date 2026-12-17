# 4. Account compromise (ID-04)

Goal: contain a taken-over mailbox account, remove what the attacker left behind and prove the account is clean before it comes back.

1. Read the incident: new country, IP and the follow-on actions. This alert needs a new-country sign-in and a new MFA method or an inbox rule, so it is rarely a traveller.
2. Run `queries/T-01-user-timeline.kql` for the user, then `queries/T-03-forwarding-rules.kql` to see whether other mailboxes got the same rule.
3. Contain, with approval for each step:
   1. `revoke-sessions`, so the stolen token stops working
   2. `require-password-reset`
   3. `delete-inbox-rule`, after you have saved the rule details to the incident as evidence
   4. `disable-account` only for escalated alerts, or when the user cannot be reached to reset
4. Remove the attacker's MFA method: in the user's authentication methods, delete the method that was added from the alert IP. Do this before the user signs in again.
5. Check what the attacker could read or send: mailbox audit for `MailItemsAccessed` and `Send` between the new-country sign-in and containment. Write the scope on the incident.
6. If the user is in the privileged accounts watchlist, a second approver is needed for every step. Use the template.
7. Close with a new rule: a Conditional Access change, a detection tweak or a user message. A closed account compromise with no change recorded will happen again.

Done when sessions, password, rule and MFA method are all dealt with, the mailbox exposure is written down and a prevention change is recorded.
