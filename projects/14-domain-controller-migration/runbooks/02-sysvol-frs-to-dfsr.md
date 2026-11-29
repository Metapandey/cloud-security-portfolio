# 02. SYSVOL from FRS to DFSR

Older domains replicate SYSVOL with FRS. Newer domain controller versions do not support FRS, so this must be finished before the first new DC is promoted. Skip this runbook if `dfsrmig /getglobalstate` already says `Eliminated`.

## Preconditions

- Domain functional level is at least Windows Server 2008 (check with `Get-ADDomain | Select DomainMode`).
- `repadmin /replsummary` shows no failures, and SYSVOL is shared on every DC (`net share`).
- A system state backup exists.

## Steps

Run on a DC that holds the PDC emulator role. After each step wait until `dfsrmig /getmigrationstate` reports that all DCs reached the state, then run the checks in `docs/command-reference.md`.

| Step | Command | State name | What changes |
|---|---|---|---|
| 1 | `dfsrmig /setglobalstate 1` | Prepared | DFSR builds a copy of SYSVOL beside FRS. Clients still use the FRS copy. |
| 2 | `dfsrmig /setglobalstate 2` | Redirected | The SYSVOL share points at the DFSR copy. FRS still runs. |
| 3 | `dfsrmig /setglobalstate 3` | Eliminated | FRS is removed. This step cannot be rolled back without a restore. |

## Rollback

- From Prepared or Redirected: `dfsrmig /setglobalstate 0` returns to the start state (waiting for every DC to confirm).
- From Eliminated: not possible with the tool. Restore from the system state backup. This is why the backup is a precondition.

## Exit criteria

`dfsrmig /getglobalstate` returns `Eliminated`, a test file written to SYSVOL on one DC appears on the others, and `dc_readiness.py` no longer reports the FRS blocker.
