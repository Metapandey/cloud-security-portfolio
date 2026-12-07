# 6. Run it week to week

Goal: catch a standing assignment, a changed setting or a doubtful activation within a week.

## Weekly

1. Export activations for the week and run `python3 scripts/activation_review.py ...`. Ask the person behind each `AR-01`, `AR-02` and `AR-04` finding.
2. Run the queries in `queries/` as alerts or a workbook: roles added outside PIM, setting changes, off-hours activations, approval delay and any break-glass sign-in.
3. Look at approval delay. If the slowest request waited a day, add an approver.

## Monthly

1. Run `pim_audit.py` and compare with last month. New critical or high findings go to the owner of the role.
2. Check the approver and reviewer groups for leavers.

## Quarterly

1. Test both break-glass accounts and record it.
2. Complete the tier 0 access reviews.

## When the approver is away

Tier 0 needs two approvers so one absence does not block a fix. If both are away during an outage, use the break-glass procedure in `templates/emergency-access-test.md`, then record the use and review it the next working day.

## Done when

- The weekly run takes less than an hour and produces no finding nobody has an answer for
