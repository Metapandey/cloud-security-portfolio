-- Run on the old instance, read only. Output feeds data/sql-databases.sample.csv (copy the layout).
-- Not run against a real instance in the environment that wrote it.

-- 1. Databases, compatibility level, recovery model, encryption
SELECT d.name, d.compatibility_level, d.recovery_model_desc, d.is_encrypted,
       CAST(SUM(mf.size) * 8.0 / 1024 / 1024 AS decimal(10,1)) AS size_gb
FROM sys.databases AS d
JOIN sys.master_files AS mf ON mf.database_id = d.database_id
WHERE d.database_id > 4
GROUP BY d.name, d.compatibility_level, d.recovery_model_desc, d.is_encrypted
ORDER BY d.name;

-- 2. Deprecated features this instance has actually used since it started
SELECT instance_name AS feature, cntr_value AS times_used
FROM sys.dm_os_performance_counters
WHERE object_name LIKE '%Deprecated Features%' AND cntr_value > 0
ORDER BY cntr_value DESC;

-- 3. Linked servers
SELECT name, product, provider, data_source FROM sys.servers WHERE is_linked = 1;

-- 4. Agent jobs and their step types (look for CmdExec and PowerShell steps that call SFTP or copy files)
SELECT j.name AS job, j.enabled, s.step_id, s.subsystem, LEFT(s.command, 200) AS command_start
FROM msdb.dbo.sysjobs AS j
JOIN msdb.dbo.sysjobsteps AS s ON s.job_id = j.job_id
ORDER BY j.name, s.step_id;

-- 5. SQL logins, which must be moved with their SIDs and password hashes
SELECT name, type_desc, is_disabled, default_database_name
FROM sys.server_principals
WHERE type IN ('S', 'U', 'G') AND name NOT LIKE '##%' AND name NOT LIKE 'NT %';

-- 6. Last CHECKDB per database (run in the context of each database, or read the error log)
-- DBCC DBINFO WITH TABLERESULTS shows dbi_dbccLastKnownGood.
