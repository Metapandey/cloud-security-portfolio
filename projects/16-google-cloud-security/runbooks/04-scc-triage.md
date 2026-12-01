# 04. Triage Security Command Center findings

Goal: turn a long finding list into a short ranked queue with owners and fix times.

Security Command Center (SCC) is an organisation level service. The Standard tier gives basic posture findings. Premium adds threat detection, compliance reports and more. Check what your tier includes before you promise coverage to anyone.

## Steps

1. **Export active findings** for the project (find the source ID with `gcloud scc sources list ORGANIZATION_ID`) and flatten them to the layout of `data/scc-findings.sample.json`:

   ```bash
   gcloud scc findings list ORGANIZATION_ID --source=SOURCE_ID \
     --filter='state="ACTIVE" AND resource.project_display_name="PROJECT_ID"' --format=json > scc-raw.json
   python3 - <<'PY'
   import json
   raw = json.load(open("scc-raw.json"))
   rows = []
   for i, item in enumerate(raw):
       f = item.get("finding", item)
       rows.append({
           "id": f"f{i + 1:02d}",
           "category": f["category"],
           "severity": f.get("severity", "LOW"),
           "state": f.get("state", "ACTIVE"),
           "findingClass": f.get("findingClass", "MISCONFIGURATION"),
           "mute": f.get("mute", "UNMUTED"),
           "resourceName": f.get("resourceName", ""),
           "createTime": f["createTime"],
       })
   json.dump(rows, open("scc-findings.json", "w"), indent=2)
   PY
   ```

2. **Rank them.**

   ```bash
   python3 scripts/scc_triage.py scc-findings.json data/scc-exceptions.sample.json config/baseline.json
   ```

3. **Work the top of the list.** Score order is exposure first, then severity, then age. Anything flagged `EXPOSED` and `SLA` goes to the owner today.

4. **Exceptions.** A finding you accept needs an entry in the exceptions file with an owner, a reason and an expiry date, and a matching record in `templates/review-record.md`. When the date passes, the script lists it as `EXPIRED` and the finding returns to the queue.

5. **Send new high and critical findings to a topic** so the team sees them without opening the console:

   ```bash
   ./scripts/enable-scc-notifications.sh ORGANIZATION_ID PROJECT_ID          # prints the commands
   ./scripts/enable-scc-notifications.sh ORGANIZATION_ID PROJECT_ID no       # runs them
   ```

6. **Mute with a reason.** Mute only findings that are accepted and recorded. A muted finding is not triaged by the script, so every mute needs an owner.

## Done when

The queue has an owner and a date on every row, no finding is past its fix time without an exception, and the topic receives a test finding.
