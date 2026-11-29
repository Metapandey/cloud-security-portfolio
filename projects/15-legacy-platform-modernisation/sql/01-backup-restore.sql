-- Side by side migration of one database. Replace every placeholder. Read runbooks/02-sql-2014-to-2022.md first.
-- Not run against a real instance in the environment that wrote it.

-- On the OLD instance: full backup, checksummed and compressed (use your backup share, not a local path)
BACKUP DATABASE [Portfolio]
  TO DISK = N'\\backup-share\sql\Portfolio_full.bak'
  WITH COMPRESSION, CHECKSUM, STATS = 10;

-- Later, at cutover: stop writes, then a final log backup
BACKUP LOG [Portfolio]
  TO DISK = N'\\backup-share\sql\Portfolio_final.trn'
  WITH CHECKSUM, NORECOVERY;   -- NORECOVERY leaves the old copy restoring, so nobody can write to it by mistake

-- On the NEW instance: restore the full backup and keep it ready for log restores
RESTORE DATABASE [Portfolio]
  FROM DISK = N'\\backup-share\sql\Portfolio_full.bak'
  WITH NORECOVERY, STATS = 10;   -- add MOVE clauses if the file paths differ

-- Restore any differentials and logs the same way, then the final log and bring it online
RESTORE LOG [Portfolio]
  FROM DISK = N'\\backup-share\sql\Portfolio_final.trn'
  WITH RECOVERY;
