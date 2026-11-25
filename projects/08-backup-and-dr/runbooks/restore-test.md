# Restore test runbook

Run per tier on a schedule: gold quarterly, silver twice a year, bronze once a year, m365 twice a year. A backup that has never been restored is a hope, not a control.

## Before you start

- [ ] Pick the asset and the recovery point (latest, plus one older monthly point once a year)
- [ ] Create or reuse an isolated resource group and virtual network with no peering and no route to production
- [ ] Note the start time. The RTO figure starts at the request, not at the first click
- [ ] Open a copy of `templates/restore-test-record.md`

## Azure VM

1. Run `scripts/Start-RestoreTest.ps1` to restore disks to a scratch storage account (never over the source VM).
2. Create a VM from the restored disks in the isolated network.
3. Boot it and log in with a break glass local account or a recovery key.
4. Check: OS boots, services start, the application opens, the database mounts and a known record is present, clock and time zone are sane.
5. For a domain controller, boot it with no network to production and follow the authoritative restore notes. Never connect a restored DC to the live domain.
6. Record the time the application answered. That is the measured RTO.
7. Delete the scratch VM, disks, storage account and network. Check that nothing is still billing.

## Files and folders

1. Use item level restore from a recovery point to an alternate location.
2. Compare a hash or a file count against the source for a sample folder.
3. Confirm permissions came back as expected.

## Microsoft 365

1. Restore one mailbox item, one SharePoint library file and one OneDrive file to a test user or an alternate location, never over live data.
2. Confirm the item opens and that metadata such as modified date is preserved.
3. Time the request to completion.

## Close out

- [ ] Result recorded: pass, partial or fail
- [ ] Measured RTO compared with the tier target; if it is higher, raise a change to the tier or the design
- [ ] Failures logged as findings with an owner and a date
- [ ] `last_restore_test_utc` updated in the protected list
