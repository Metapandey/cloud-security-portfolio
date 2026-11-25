# Backup appliance runbook (Datto BCDR style)

Applies to a local backup appliance that takes image level copies of servers, keeps them on the device, and replicates them to a vendor cloud. The steps are generic. Use the vendor console for exact screens.

## Routine checks (weekly)

- [ ] Every protected machine shows a successful backup inside its tier RPO
- [ ] Screenshot verification or boot test result is clean for each machine (the appliance can boot a recovered copy and capture a screen)
- [ ] Offsite replication is current, with no large backlog
- [ ] Appliance storage has headroom and retention tiers match `config/retention-tiers.json`
- [ ] Alerts go to a monitored mailbox or ticket queue, not one person

## Restore options, fastest first

1. File restore: mount a recovery point and copy the files back.
2. Local virtualisation: boot the latest copy as a VM on the appliance while the server is repaired. Good for hardware failure.
3. Cloud virtualisation: boot the replicated copy in the vendor cloud with a VPN to the site. Good for site loss.
4. Bare metal or image restore to new hardware or a cloud VM.

## Test

Twice a year, virtualise one machine per tier locally and one in the cloud. Check the application, record the time to usable, and shut it down. Use `templates/restore-test-record.md`.

## Failover decision

If the site is down and expected to stay down longer than the RTO, declare a disaster, notify the owners, virtualise machines in boot order, point DNS and VPN to the cloud copies, and record every time. Failback means taking a fresh image of the cloud copy, restoring it to repaired hardware, and cutting back in a window.
