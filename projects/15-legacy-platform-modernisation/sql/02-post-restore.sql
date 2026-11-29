-- Run on the NEW instance after the restore. One database at a time.
-- Not run against a real instance in the environment that wrote it.
USE [Portfolio];

-- 1. Keep the old compatibility level first, so behaviour is unchanged on day one
SELECT name, compatibility_level FROM sys.databases WHERE name = DB_NAME();

-- 2. Turn on Query Store and let it collect a baseline of real workload before changing anything
ALTER DATABASE [Portfolio] SET QUERY_STORE = ON;
ALTER DATABASE [Portfolio] SET QUERY_STORE (OPERATION_MODE = READ_WRITE, QUERY_CAPTURE_MODE = AUTO);

-- 3. Consistency check and statistics
DBCC CHECKDB (N'Portfolio') WITH NO_INFOMSGS, ALL_ERRORMSGS;
EXEC sp_updatestats;

-- 4. Orphaned users after a restore: list them, then fix each with ALTER USER ... WITH LOGIN
SELECT dp.name AS orphaned_user
FROM sys.database_principals AS dp
LEFT JOIN sys.server_principals AS sp ON dp.sid = sp.sid
WHERE dp.type IN ('S', 'U', 'G') AND sp.sid IS NULL AND dp.name NOT IN ('guest', 'INFORMATION_SCHEMA', 'sys', 'dbo');
-- ALTER USER [app_user] WITH LOGIN = [app_user];

-- 5. After the baseline week and the application tests, raise the level (SQL Server 2022 is 160)
-- ALTER DATABASE [Portfolio] SET COMPATIBILITY_LEVEL = 160;
-- If a query regresses, use Query Store to force the previous plan, then fix the query.
