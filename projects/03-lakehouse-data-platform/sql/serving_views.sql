-- Serving layer for Power BI on Azure Synapse serverless SQL.
-- Reads the gold Delta table directly from the lake. Replace the storage account name.
-- Run in a database on the serverless pool, as a user with Storage Blob Data Reader on gold.

CREATE SCHEMA serving;
GO

CREATE VIEW serving.daily_sales AS
SELECT
    order_date,
    region,
    revenue,
    orders
FROM OPENROWSET(
    BULK 'https://stcontosodata.dfs.core.windows.net/gold/sales/daily_sales/',
    FORMAT = 'DELTA'
) AS gold;
GO

-- Power BI connects to this view, not to the lake. Grant read on the schema only.
-- CREATE USER [analysts-group] FROM EXTERNAL PROVIDER;
-- GRANT SELECT ON SCHEMA::serving TO [analysts-group];
