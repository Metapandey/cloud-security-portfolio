# On-call runbook

## What pages and what does not

| Signal | Action | Why |
|---|---|---|
| Fast burn alert (severity 1) | Page the on-call engineer | At this rate the monthly error budget is gone in about two days |
| Slow burn alert (severity 3) | Ticket to the team queue, next working day | Real but not urgent |
| Single failed request, CPU spike, one pod restart | Nothing, unless it moves an SLI | Alerting on causes instead of user impact burns out the rota |

## When paged

1. Acknowledge within 5 minutes so the alert does not escalate.
2. Open the alert, read the description, follow the linked runbook.
3. Post in the incident channel: what you see, what you are checking. Short and timestamped.
4. If customers are affected for more than 15 minutes, or you are unsure, declare an incident and name an incident lead. The lead coordinates, the engineer fixes.
5. Mitigate first: roll back, swap slots back, scale out, fail over. Find the root cause later.
6. When the burn rate is back under the threshold and the short window is clean, the alert closes on its own. Confirm and post the end time.
7. Every page gets a short note. Every incident over 30 minutes of customer impact gets an RCA within five working days (`templates/rca-template.md`).

## Handover

At the end of the rota, hand over: open incidents, open tickets from slow burn alerts, any alert that fired without real impact (it needs tuning), and anything that was fixed by hand and is not yet in code.

## Health of the rota

Review monthly: pages per week, pages out of hours, false pages, time to acknowledge. More than two out-of-hours pages a week, or any false page, gets an action to fix the alert or the system.
