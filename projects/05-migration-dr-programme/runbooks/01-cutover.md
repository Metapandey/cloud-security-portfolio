# Cutover runbook (one wave)

Use one copy per wave. Fill in the bracketed values. Do not start without an approved change and a named rollback decision maker.

## Before the window (T minus 7 days to T minus 1 hour)
- [ ] Replication healthy for every machine in the wave for at least 24 hours
- [ ] A test failover into an isolated network passed and was signed off by the application owner
- [ ] Rollback criteria and the point of no return written down (see `02-rollback.md`)
- [ ] DNS TTLs lowered ahead of time
- [ ] Backup of every source machine taken and verified
- [ ] Communication sent to users and the service desk
- [ ] Contacts and bridge details in the change record

## Window
| Step | Action | Owner | Time | Done |
|---|---|---|---|---|
| 1 | Stop writes at the source (application stopped, users out) | App owner | | [ ] |
| 2 | Confirm final replication sync and the recovery point to use | Migration engineer | | [ ] |
| 3 | Run failover to the latest recovery point | Migration engineer | | [ ] |
| 4 | Attach NICs, NSGs and route tables per design | Network engineer | | [ ] |
| 5 | Update DNS or load balancer records | Network engineer | | [ ] |
| 6 | Start application, run smoke tests | App owner | | [ ] |
| 7 | Rollback decision point: go or no go | Change manager | | [ ] |
| 8 | Commit failover, turn on backup and monitoring | Migration engineer | | [ ] |
| 9 | Tell users and the service desk | Change manager | | [ ] |

## After the window
- [ ] Hypercare for [number] business days with a named contact
- [ ] Source machines kept powered off, not deleted, until the retention date in the change record
- [ ] Lessons noted for the next wave
