# Monthly FinOps review

Run this in the first week of the month, for each customer or business unit. It takes about an hour once the reports are in place.

## Before the meeting

1. Export the daily cost for last month and this month so far (Cost Management export to a storage account, or the CSV download).
2. Run the reports:
   ```bash
   python3 scripts/cost_report.py <cost-export.csv> config/budgets.yaml
   python3 scripts/tag_compliance.py <inventory.csv> config/tagging-standard.json
   python3 scripts/rightsizing.py <inventory.csv> config/vm-sizes.json config/finops-rules.yaml --csv savings.csv
   ```
   The inventory comes from Resource Graph or `az resource list`, joined with the CPU and memory peaks from Azure Monitor.
3. Run the Resource Graph queries in `queries/` for orphaned disks, idle IPs, old snapshots and empty plans.
4. Fill in `templates/customer-cost-report.md` for each customer.

## Agenda

| Step | Question | Output |
|---|---|---|
| 1 | Did we stay inside the budget, and what does the forecast say? | Status per customer: ok, warn or over |
| 2 | What moved most since last month, and was it planned? | Named reason per mover, or an open question for the owner |
| 3 | Any anomalies or unexpected days? | Link to the anomaly response record |
| 4 | How much cost has no owner or cost centre? | Tag compliance percentage, backlog owner and date |
| 5 | Which savings are ready? | Ranked list from `savings.csv`, each with an owner |
| 6 | Reservation coverage and utilisation | Buy, hold or exchange decision (see `reservation-decision.md`) |
| 7 | Decisions and actions | Actions with owner and date, written into the report |

## Rules of the meeting

- A saving is only counted when it is done and the next bill shows it. Recommendations are not savings.
- Savings that touch production (resize, delete, reservation) need the service owner to say yes in the record.
- Anything unowned for two cycles goes to the customer's technical lead as an escalation.
