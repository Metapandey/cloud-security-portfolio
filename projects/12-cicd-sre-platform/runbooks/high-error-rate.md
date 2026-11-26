# High error rate (fast burn alert)

## Check (first 10 minutes)

1. Was there a deployment in the last two hours? Check the pipeline run history for the Prod stage.
2. Run `queries/sli-availability.kql` with a 5 minute bin for the last 3 hours. Find when the errors started.
3. Break the errors down:

```kusto
AppRequests
| where TimeGenerated > ago(1h) and AppRoleName == "checkout-api" and toint(ResultCode) >= 500
| summarize Count = sum(ItemCount) by Name, ResultCode
| top 10 by Count
```

4. Check dependencies:

```kusto
AppDependencies
| where TimeGenerated > ago(1h) and AppRoleName == "checkout-api"
| summarize Calls = sum(ItemCount), Failed = sumif(ItemCount, Success == false), P95 = percentile(DurationMs, 95) by Target, Type
| order by Failed desc
```

5. Check Azure Service Health for the region and services in use.

## Mitigate

| Cause | Action |
|---|---|
| Started with a deployment | Swap the staging slot back: `az webapp deployment slot swap -g <rg> -n <app> --slot staging --target-slot production`. The previous version is still in staging after a swap. |
| A dependency is failing | Turn on the fallback or feature flag for that dependency, or fail over if it has a secondary |
| Load higher than capacity | Scale out the App Service plan, then check the database tier |
| Azure platform issue | Follow Service Health, fail over to the secondary region if the plan allows, keep customers informed |

## Close

- Burn rate below threshold in both windows, alert closed
- Timeline posted in the incident channel
- RCA opened if impact was over 30 minutes
