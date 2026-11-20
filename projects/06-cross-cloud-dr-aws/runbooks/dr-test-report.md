# DR test report

Fill in one report for each drill. Keep it with the evidence. A test that is not written down did not happen.

| Field | Value |
|---|---|
| Application | |
| Test date | |
| Type | Tabletop / Partial / Full failover and failback |
| Incident lead | |
| Operator | |
| Target recovery time (RTO) | |
| Target data loss window (RPO) | |

## Timeline

| Step | Time | Who | Notes |
|---|---|---|---|
| Failover declared | | | |
| Replication state recorded | | | |
| Database promoted | | | |
| Application tier healthy | | | |
| DNS answers with DR | | | |
| Verification complete | | | |
| Failback started | | | |
| Failback complete | | | |

## Results

| Measure | Target | Actual | Met? |
|---|---|---|---|
| Recovery time (declared to verified) | | | |
| Data loss window (from replication state) | | | |
| Failback time | | | |

## Evidence

- [ ] Output of the replication state query before the failover
- [ ] Output of the scaling status and target health
- [ ] DNS answer before and after
- [ ] Verification checks and results
- [ ] Logs or screenshots, with any real names removed

## Findings and actions

| Finding | Impact | Action | Owner | Due |
|---|---|---|---|---|
| | | | | |

## Sign-off

Incident lead: ______________________  Date: ____________
Service owner: ______________________  Date: ____________
