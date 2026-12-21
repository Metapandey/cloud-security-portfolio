# 1. Agree the baseline

Goal: decide which controls apply, who owns each one and who signs exceptions, before any setting changes.

1. Read `config/baseline-standard.json` with the security owner and the heads of messaging, collaboration and identity. Each control has a reason (`why`), the setting, the fix and an owner role.
2. Mark any control that does not apply. A control the tenant cannot meet because of licences (for example EXO-07 without Defender for Office 365) is recorded as an exception with a date to revisit, not deleted.
3. Name the people: one owner per area, one approver for exceptions who is not the owner, and one person who reads the monthly drift report.
4. Choose the rings for staged controls: a pilot group of 10 to 20 people from IT and one business team, then a wave of one or two departments, then everyone.
5. Confirm two break-glass accounts exist and are excluded from every Conditional Access policy that the baseline touches. Setting changes in this baseline do not use them, but a mistake in project 18 style policies would.
6. Agree the exception rules in the standard: at most 180 days, an owner and an approver on every record, and no exceptions on Critical controls.

Done when the standard is signed off, owners and the approver are named, the rings are agreed and the pilot group exists.
