# 01. Assess and sequence

Goal: one list of what is old, what depends on it, and the order to move it, before anything changes.

1. Inventory each workstream with the matching script or query:
   - SQL: `sql/00-inventory.sql`, copied into `data/sql-databases.sample.csv` layout, then `python3 scripts/sql_readiness.py`.
   - Clients of SQL: list every ODBC DSN, connection string and linked server (registry export, config repositories, job steps). Fill the layout of `data/connections.sample.csv` and run `connection_inventory.py`.
   - File servers: size, file count, longest path, ACL groups, alternate streams per share. Run `fileshare_check.py`.
   - Linux: run `scripts/almalinux-preflight.sh` on each host.
2. Clear the blockers, give every warning an owner and a date.
3. Group the work into waves: small and low risk first, the business critical database last, and never two critical moves in the same window.
4. For each wave write a cutover plan in the JSON layout of `data/cutover-plan.sample.json` and run `python3 scripts/cutover_plan.py` on it. It must show an owner, a check and a rollback for every step, fit the window, and name the point of no return.
5. Agree the rollback window per wave and who may call a rollback.

Exit criteria: zero blockers, owners on every row, plan files that pass the checker, approvals recorded in `templates/migration-record.md`.
