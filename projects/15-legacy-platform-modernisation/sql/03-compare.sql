-- Run on the old and the new instance, compare the two outputs. Row counts are a first check, not proof.
-- Not run against a real instance in the environment that wrote it.
USE [Portfolio];
SELECT s.name AS schema_name, t.name AS table_name, SUM(p.rows) AS row_count
FROM sys.tables AS t
JOIN sys.schemas AS s ON s.schema_id = t.schema_id
JOIN sys.partitions AS p ON p.object_id = t.object_id AND p.index_id IN (0, 1)
GROUP BY s.name, t.name
ORDER BY s.name, t.name;

-- Add business checks the owner trusts: last order date, sum of balances, count of open items.
