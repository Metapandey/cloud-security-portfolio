# Cost anomaly response

Trigger: `scripts/cost_report.py` flags a day, a Cost Management anomaly alert fires, or a budget forecast alert arrives earlier than expected.

## First hour

1. **Confirm it is real.** Open Cost analysis, group by resource group, then by resource. Check the day is not a one-off charge such as a reservation purchase or a licence true-up.
2. **Find the owner.** Read the `owner` and `application` tags on the top resources. If they are missing, use the resource group, the activity log (who created it) and the subscription owner.
3. **Ask the owner one question:** is this expected? Give them the resource name, the daily cost and the date it started.
4. **If not expected, stop the spend with the least damage:**
   - Dev or test: deallocate or scale down. Do not delete until the owner agrees.
   - Production: do not change anything without the service owner. Open an incident if customers are affected.
   - Suspected misuse or compromise (unknown regions, GPU or large compute nobody asked for): treat it as a security incident and follow the incident runbook from project 38.
5. **Write down** what it was, how long it ran and the cost.

## Within a week

- Add the cause to the review record.
- Add a control so it cannot repeat: a policy on allowed sizes or regions, a budget on that resource group, an auto-shutdown schedule, or a quota.
- If the same owner has two anomalies in a quarter, review their environment together.

## Typical causes seen in labs and test subscriptions

| Cause | Control |
|---|---|
| Scale set or cluster left at a high node count after a test | Autoscale maximum, budget alert on the group |
| Large VM size picked for a short test and never shut down | Allowed sizes policy in non-production, auto-shutdown |
| Data egress or cross-region traffic from a copy job | Review the architecture, move compute near the data |
| Orphaned disks and snapshots after a rebuild | Weekly Resource Graph clean-up list |
