# Notes on role settings

Things that cost time in a rollout, written down so the next one is shorter.

- **Break-glass and the Global Administrator policy.** A role policy applies to every assignment, so it cannot allow one account to stay active and refuse the rest. The catalog lets Global Administrator keep permanent active assignments, and `pim_audit.py` flags every holder that is not a break-glass account (`PA-01`). Every other role refuses permanent active assignments in the policy.
- **Authentication context or MFA, not both.** The activation prompt either asks for MFA or points to a Conditional Access authentication context. The renderer uses the context for tier 0 when you give it a claim value and MFA otherwise.
- **Approval by group.** The approval rule takes a group of approvers. The group size is not part of the rule, so the two-approver minimum is checked from the exports (`PA-05`), not enforced by PIM.
- **The approver is not the requester.** Keep the approver group away from the people who activate tier 0 roles, or check `AR-04` every week.
- **Eligible is a path, not a promise.** An eligible assignment is only useful if activation works. That is why a conversion is tested with a real activation before the old assignment goes.
- **Workload identities.** An application with a standing role does not activate anything. Replace its role with a narrower permission (project 23) instead of making it eligible.
- **Licences.** PIM needs Microsoft Entra ID P2 or Microsoft Entra ID Governance for the people who use it. Check your own licensing before a pilot.
