# Rollback runbook

A rollback is a planned path, not an improvisation. Agree it before the window.

## Triggers (examples, set per application)
- A smoke test fails and cannot be fixed within [30] minutes
- Data integrity check fails
- Performance is below the agreed threshold
- The window will overrun the business deadline

## Point of no return
Rollback is cheap until new data is written at the target. After the first production write, going back means moving data back. State the point of no return in the change record and get the decision maker to accept it.

## Steps before the point of no return
1. Stop the application at the target.
2. Revert DNS or load balancer records.
3. Power on the source machines (they were kept off, not deleted).
4. Confirm the application at the source passes its smoke tests.
5. Tell users and record the reason for the rollback.
6. Disable replication or reset it, and reschedule the wave.

## Steps after the point of no return
1. Freeze changes and call the decision maker.
2. Decide between fix-forward and a data copy back to the source.
3. If copying back, capture the data written since cutover first, then restore the source from the pre-cutover backup and replay.
4. Write an incident record.
