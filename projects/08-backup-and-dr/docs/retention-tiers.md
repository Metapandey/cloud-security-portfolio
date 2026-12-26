# Retention tiers

A tier is a promise: how much data you can lose (RPO), how long recovery takes (RTO) and how long old copies are kept. Put every asset in one tier so that policy, cost and test frequency follow from one decision.

| Tier | Typical assets | Backup frequency | RPO | RTO | Daily | Weekly | Monthly | Replication to DR |
|---|---|---|---|---|---|---|---|---|
| gold | Core databases, domain controllers, ERP | 4 hours | 4 h | 4 h | 30 days | 12 weeks | 12 months | Yes |
| silver | Line of business servers, file servers, remote devices | Daily | 24 h | 12 h | 14 days | 8 weeks | 6 months | Yes |
| bronze | Test and development | Daily | 48 h | 72 h | 7 days | 4 weeks | None | No |
| m365 | Mail, SharePoint, OneDrive, Teams | 8 hours | 8 h | 24 h | 90 days | 52 weeks | 36 months | No |

These numbers are synthetic examples. Real values come from the business impact analysis, legal hold and retention rules, and the budget. `scripts/validate-retention.py` catches contradictions such as an RPO shorter than the backup interval.

The gold tier uses an Enhanced (V2) VM backup policy, because a Standard policy runs once a day at most. The 4 hourly points are snapshots kept with the VM's region, and Azure Backup copies to the vault less often. So the 4 hour RPO covers a deleted file or a bad change. Loss of the whole region is covered by the Site Recovery replica, not by the vault copy. A VM that moves to an Enhanced policy cannot go back to a Standard one. `queries/rpo-breach.kql` checks each item against the RPO of its own tier.

## Why the layers differ

- Azure Backup gives point in time copies of VMs and files inside a vault with soft delete. It is the layer for "someone deleted something" and for ransomware recovery.
- Site Recovery keeps a running replica in another region. It is the layer for "the region or site is down" and gives a much shorter RTO than a restore.
- A backup appliance with local and cloud copies, such as Datto BCDR, covers servers and sites where an on-site restore or virtualised boot of the last copy is the fastest route. Use it where the customer already runs it. The runbook is in `runbooks/datto-bcdr-notes.md`.
- Microsoft 365 data needs its own backup. Native retention and recycle bins are not a backup, because they do not protect against a compromised admin or a long running deletion nobody noticed.

## The 3-2-1 test

Three copies, on two kinds of storage, one off site and out of reach of the production admin accounts. Check each tier against that sentence, then check that the vault admin role is not held by the same accounts that administer the servers.
