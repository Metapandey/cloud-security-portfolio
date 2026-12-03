#!/usr/bin/env python3
"""Check app registrations and service principals for the workload identity baseline.

Usage:
  workload_check.py SERVICE_PRINCIPALS.json BASELINE.json [--today YYYY-MM-DD]

SERVICE_PRINCIPALS.json: list of {name, appId, type (application or managedIdentity), owners,
lastSignIn (optional, WI-05 is skipped without it), credentials [{type secret, certificate or federated, startDate, endDate}],
applicationPermissions []}. scripts/collect-entra-exports.sh writes it.

Checks
  WI-01  Client secret on an app that holds broad application permissions
  WI-02  Client secret older than the baseline allows
  WI-03  Secret that has expired but is still on the app
  WI-04  Application with no owner
  WI-05  No sign-in for 90 days
  WI-06  Secret lifetime longer than the baseline allows

Managed identities and federated credentials have no secret to rotate, so they pass WI-01 to WI-03.
Exit code 0 when clean, 1 when any finding is reported, 2 on bad usage.
"""
import argparse
import sys

from ztlib import finding, load_json, parse_day, print_findings, severity_counts, sort_findings, today_or


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sps")
    ap.add_argument("baseline")
    ap.add_argument("--today")
    args = ap.parse_args()
    sps = load_json(args.sps)
    cfg = load_json(args.baseline)["workload"]
    today = today_or(args.today)
    out = []
    for sp in sps:
        name = sp["name"]
        secrets = [c for c in sp["credentials"] if c["type"] == "secret"]
        broad = sorted(set(sp["applicationPermissions"]) & set(cfg["broadPermissions"]))
        if secrets and broad:
            out.append(finding("WI-01", "HIGH", name, "client secret on an app with " + ", ".join(broad), "Move to a managed identity or a federated credential, then remove the secret."))
        for c in secrets:
            age = (today - parse_day(c["startDate"])).days
            life = (parse_day(c["endDate"]) - parse_day(c["startDate"])).days
            if parse_day(c["endDate"]) < today:
                out.append(finding("WI-03", "LOW", name, f"secret expired {c['endDate']} and is still on the app", "Delete it."))
            elif age > cfg["maxSecretAgeDays"]:
                out.append(finding("WI-02", "MEDIUM", name, f"secret is {age} days old, limit {cfg['maxSecretAgeDays']}", "Rotate it, or replace it with a federated credential."))
            if life > cfg["maxSecretLifetimeDays"]:
                out.append(finding("WI-06", "LOW", name, f"secret lifetime {life} days, limit {cfg['maxSecretLifetimeDays']}", "Issue shorter lived secrets."))
        if cfg["requireOwner"] and sp["type"] == "application" and sp["owners"] == 0:
            out.append(finding("WI-04", "MEDIUM", name, "application has no owner", "Assign two owners, or retire the app."))
        idle = (today - parse_day(sp["lastSignIn"])).days if sp.get("lastSignIn") else 0
        if idle > 90:
            out.append(finding("WI-05", "LOW", name, f"no sign-in for {idle} days", "Disable it for a month, then delete."))
    out = sort_findings(out)
    if out:
        print_findings(out)
        print(f"\n{len(out)} findings: {severity_counts(out)}")
    else:
        print("No findings.")
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main())
