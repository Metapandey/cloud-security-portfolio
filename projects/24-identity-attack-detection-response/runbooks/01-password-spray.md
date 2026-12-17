# 1. Password spray (ID-01)

Goal: decide whether a spray reached any account, close the door and make sure the next one is seen sooner.

1. Open the incident. Read the IP address, the number of users, the failure count and `SucceededUsers`. A success in the window means treat it as a compromise, not just an attempt.
2. Run the read-only checks. They need no approval:

   ```bash
   python3 scripts/respond_plan.py config/detection-standard.json alerts.json --now <time>
   ```

   Run `queries/T-01-user-timeline.kql` for every user in `SucceededUsers`. Look for a new MFA method, a new inbox rule or a new consent after the success.
3. If an account in `SucceededUsers` is a break-glass account, stop and call the incident lead. The plan shows REFUSED for it on purpose.
4. For each other succeeded user, ask for approval (`templates/response-approval.json`) for `revoke-sessions` and `require-password-reset`. Run the approved commands, then confirm a new sign-in is asked for MFA.
5. Block the source. Add the IP to the named location that a block policy uses, with approval. Keep the policy in report-only for a day if the address could be shared, such as an office or a mobile carrier.
6. Check the other direction: the same IP may have hit other apps. Search the IP across `SigninLogs` and `AADNonInteractiveUserSignInLogs` for the last 7 days.
7. Close with the template in `templates/incident-record.md`. If the spray worked because a user had no MFA, raise it with the Conditional Access owner (project 18) and record the change on the incident.

Done when every succeeded user has fresh sessions and a new password, the IP is blocked or the reason it is not is written down, and the incident names the control that would have stopped it.
