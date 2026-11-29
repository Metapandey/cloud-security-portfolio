# Cutover record

| Field | Value |
|---|---|
| Date and time started | |
| Operator | |
| Change reference | |

## Steps taken

| Step | Command or action | Result | Time taken |
|---|---|---|---|

## Checks after the cutover

| Check | Expected | Actual |
|---|---|---|
| `netdom query fsmo` | All five roles on planned DCs | |
| `repadmin /replsummary` | 0 failures | |
| `dfsrmig /getglobalstate` | Eliminated | |
| `post_cutover_check.py` | 0 blockers | |
| Old DC authentication events (KQL) | Falling to near zero | |

## Rollback rehearsal

| Scenario | Done in lab on | Time to recover | Notes |
|---|---|---|---|

## Result

Done, done with exceptions, or rolled back. Open items and owners:
