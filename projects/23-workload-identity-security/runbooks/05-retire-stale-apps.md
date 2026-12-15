# 5. Retire stale apps

Goal: apps that nobody uses stop being a way in, without breaking something that only runs once a quarter.

1. List the retire candidates:

   ```bash
   python3 scripts/migration_plan.py config/workload-standard.json exports/apps.json
   ```

2. For each one, ask the recorded owner and the team that deployed it. Record the answer in `templates/app-retirement-record.md`. A quarterly or yearly job looks stale for 90 days, so check for those before you disable.
3. Disable the service principal (`accountEnabled` set to false), not the app registration. Failed sign-ins in `queries/failed-sp-signins.kql` will show anything that still depended on it.
4. Wait the disable period from the standard (30 days by default). Remove the credentials and permissions in that time.
5. Delete the app registration. Deleted registrations can be restored from the recycle bin for 30 days, so keep the record that says where it was.

Done when every stale app is deleted or has a written reason and a review date.
