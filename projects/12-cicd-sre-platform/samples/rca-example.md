# RCA: Checkout errors after a configuration change (synthetic example)

| Field | Value |
|---|---|
| Incident ID | INC-0000 (synthetic) |
| Service | checkout-api |
| Date | 2026-11-26 |
| Duration of customer impact | 2 hours 50 minutes |
| Severity | 2 |
| Error budget used | About 9 percent of the 28 day availability budget (from `scripts/slo_report.py` data) |

## Summary

Between 21:00 and 23:50 UTC about 2 percent of checkout requests failed with a server error. A connection pool setting was lowered in the app configuration outside the pipeline. The fast burn alert paged at 21:52, after the long window passed the threshold. The setting was restored and errors stopped.

## Timeline (UTC)

| Time | Event |
|---|---|
| 20:58 | Connection pool limit changed in the portal |
| 21:00 | Server errors rise to about 2 percent |
| 21:52 | Fast burn alert pages on-call |
| 21:56 | Acknowledged |
| 22:20 | No deployment found, dependency query shows database connection timeouts |
| 23:45 | Setting traced through the Activity Log and restored |
| 23:50 | Errors back to normal, alert closes on its own |

## Root cause

The connection pool limit was changed by hand to test a theory during an earlier performance review and was not reverted. The app setting was not managed in code, so no review or drift check saw it.

## Actions

| Action | Type | Owner | Due |
|---|---|---|---|
| Move all app settings into the Bicep or Terraform for the app | Prevent | platform-team | 2 weeks |
| Remove standing portal write access to production (just-in-time only) | Prevent | security-owners | 1 month |
| Add the app settings to the nightly drift check (project 11) | Detect | platform-team | 2 weeks |
| Add a dependency timeout panel to the service dashboard | Detect | payments-team | 1 week |
