# Notes and gotchas

Things that go wrong in practice with risk-based sign-in protection. Confirm each one in a lab tenant, because Microsoft changes names and flows.

- **Licence.** Risk conditions in Conditional Access need Microsoft Entra ID P2 (Microsoft Learn, "Risk-based access policies"). A tenant without it cannot create these policies, so the deploy script will fail at the first call.
- **MFA must exist before the policy does.** Microsoft states that a user who has not registered a method that satisfies the requirement is blocked and needs an administrator. That is the reason `readiness_check.py` runs before any ring is switched on.
- **Secure password change is not an ordinary password change.** A change made outside the risky user flow does not remediate the risk. For synced users, password writeback must be on, or the flow cannot finish.
- **MFA and password change go together.** The user risk policy pairs both under AND. A policy with password change alone is flagged by `RP-04`.
- **Microsoft now also offers a "Require risk remediation" control for user risk.** It picks the right flow for passwordless users as well. This kit uses MFA plus password change because that is the form that can be written as a plain Graph body. Check the current Graph schema and the portal before choosing, and compare the policy after creating it, because the portal may add session controls on its own.
- **Risk is calculated after the fact for some detections.** A detection can arrive minutes or hours after the sign-in, so user risk can rise when nobody is signing in. Do not read an empty report-only day as proof.
- **Report-only shows what would happen, not how people feel about it.** A prompt rate that looks small across all sign-ins can be many prompts for the few people behind a VPN. Group by user as well as by day.
- **Named locations and compliant devices cut noise.** Marking the head office and the approved VPN egress as trusted locations lowers some detections. Do it for ranges you control and review them yearly.
- **Admins are blocked on purpose.** CA-22-03 and CA-22-04 block admins at high risk because an admin should not be able to clear their own risk. The break-glass group is excluded from every policy, and its own sign-ins are watched separately.
- **Dismiss and confirm are decisions.** Dismissing risk for a user that really is compromised hides an attacker. Every dismiss needs a verified callback and a case record (`templates/risky-user-case-record.md`).
- **Guests and workload identities.** This kit covers member users and admins. Guests are evaluated differently, and risk for service principals is a separate feature (project 23).
- **Column and operation names in KQL.** The queries use `RiskLevelDuringSignIn`, `RiskLevelAggregated`, `AADRiskyUsers` and `AADUserRiskEvents`. They were not run against a workspace. Check that the diagnostic settings send those tables to your workspace.
