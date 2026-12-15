# 2. Stop the outages and fix ownership

Goal: nothing expires by surprise and nothing high privilege is left without an owner.

1. Take `WI-02` rows first. A credential that expires in under 14 days is an outage. Add the replacement credential, deploy it, then remove the old one. Never remove the old one first.
2. Take `WI-01` rows. Remove expired credentials. An expired secret is harmless today and a clutter tomorrow.
3. Take `WI-04` rows that are HIGH. Find the real owner from the team that deploys the workload, from change records or from the sign-in IP. Add two owners. If nobody owns it, treat the app as a retire candidate (runbook 5).
4. Set up the alert for new expiries with a query on the credential list, and add a calendar owner for each rotation that cannot move yet.
5. Record every exception in `templates/credential-exception.md` with an end date.

Done when the audit shows no `WI-01`, no `WI-02` and no HIGH `WI-04`.
