# Notes and gotchas

Things that go wrong in identity posture assessments. Confirm each one in your own tenant.

- **Report-only is not enforcement.** A policy in report-only protects nothing. The standard scores it PARTIAL, and CA-05 asks that none stays there longer than 30 days.
- **Graph has no "report-only since" date.** The collector uses the policy modified date. A later edit resets the age, so ask the customer when the policy went to report-only.
- **A risk-based policy is not the baseline policy.** A policy that asks for MFA only at medium sign-in risk does not satisfy CA-01. The checker skips risk-conditioned policies for baseline controls.
- **Excluded users and groups are the weak spot.** Exclusions in CA-04 are counted from enabled and report-only policies. A group exclusion hides its members, so read the group.
- **Group-assigned roles.** The collector reads direct assignments. A role assigned to a role-assignable group is not expanded, so a privileged user can be missing from PIM and role counts. Check group assignments by hand.
- **Role counts mix users and service principals.** ROLE-01 counts users. ROLE-02 reports service principals separately, and project 23 covers how to replace them.
- **Break-glass accounts are inputs.** Graph cannot say which accounts are break-glass. The list comes from the customer, and so does the answer on the alert.
- **Registration is not use.** MFA-01 measures registration, not how often MFA is asked. Q-02 shows sign-ins that used a single factor.
- **Licences limit evidence.** Sign-in activity, Identity Protection, PIM and access reviews need Entra ID P1 or P2 or Governance. A missing section is NOT ASSESSED and is left out of the score.
- **Domain restriction has no stable endpoint.** GST-05 depends on a value you pass to the collector.
- **The score is relative.** It measures a tenant against this standard on one day. It is not a certification and not a comparison between customers.
- **Protect the export.** It holds real user names when run on a real tenant. Keep it out of repositories and delete it when the engagement ends.
