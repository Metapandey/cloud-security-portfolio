# 6. Approvals and playbooks

Goal: set up the response so that reading and enriching are automatic and anything disruptive waits for a person.

## The rule

| Tier | What it does | Who triggers it |
|---|---|---|
| 0 | Reads or comments. Changes nothing in the tenant | Automation rule on incident creation |
| 1 | Revokes, disables, removes or blocks | An analyst, after an approval record exists |
| Refused | Any tier 1 action on a break-glass account | Nobody. The incident lead does it by hand |

Privileged accounts, listed in the `PrivilegedAccounts` watchlist, need a second approver. An approval is valid for 240 minutes, needs a ticket and cannot be given by the person who asked for it. These limits live in `config/detection-standard.json` under `approval`.

## Set up

1. Deploy the rules and watchlists (README, Deploy section).
2. Deploy `playbooks/enrich-incident.logicapp.json` to a resource group. Give its managed identity the Microsoft Sentinel Responder role on the workspace. Add an automation rule that runs it when an incident is created by one of the four rules.
3. Deploy `playbooks/revoke-sessions-with-approval.logicapp.json`. Give its managed identity the Sentinel Responder role and the Microsoft Graph application permission `User.RevokeSessions.All`. Authorise its Office 365 connection with the approver's mailbox owner account, and set `ApproverEmail` and `BreakGlassAccounts`. Do not attach it to an automation rule. An analyst runs it from the incident.
4. Test both with a lab incident before any real one. Check that a break-glass account gets the refusal comment, that Reject takes no action and that nothing runs without a click on Approve.

## Per incident

1. Run `scripts/respond_plan.py` on the alerts. Read the WAITING rows.
2. Fill in `templates/response-approval.json` for each action, with a ticket. The approver adds their name and the time.
3. Run the plan again with `--approvals`. APPROVED rows print the command. Run it yourself, then note the result on the incident.
4. Keep the approval files with the incident. They are the audit trail of who allowed what.

Done when a lab incident goes through all three outcomes (approved, rejected, refused) as described and the approval files are stored with it.
