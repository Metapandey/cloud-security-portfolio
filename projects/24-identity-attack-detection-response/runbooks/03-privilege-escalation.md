# 3. Privilege escalation (ID-03)

Goal: confirm that every permanent privileged role assignment was intended, and turn the unintended ones into eligible assignments or remove them.

1. Read the incident: who assigned which role to whom, and whether the target is a guest or a new account. Escalated rows are a critical role, a guest or an account under seven days old.
2. Ask the actor and their manager through a channel other than the one the actor might have lost: was this planned? Look for a change ticket. An actor who denies it means treat the actor account as compromised and open an ID-04 style review.
3. Run `queries/T-01-user-timeline.kql` for the target and the actor. Look at what the target did after the assignment.
4. If it was not planned, ask for approval to run `remove-role-assignment` and `revoke-sessions` for the target. For an escalated alert the plan also offers `disable-account`.
5. If it was planned but permanent, ask the role owner to make it eligible through PIM (project 19) with a justification and an end date.
6. Check for a second assignment. Search the audit log for other role changes by the same actor in the last 7 days.
7. Close with the incident record.

Done when the role is removed or eligible, the actor's sessions were reviewed and the incident records who approved what.
