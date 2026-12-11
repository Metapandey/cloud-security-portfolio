#!/usr/bin/env python3
"""Check SCIM provisioning settings and recent results against the standard.

Usage:
  scim_check.py STANDARD PROVISIONING [--today YYYY-MM-DD]

Checks SC-01 to SC-08 and prints a log summary for each application.
Exit code 1 when anything is found, 0 when clean. Standard library only.
"""
import argparse
import sys

import ssolib as L


def rate(summary):
    total = sum(v["Success"] + v["Failure"] for v in summary.values())
    bad = sum(v["Failure"] for v in summary.values())
    return total, bad, (100.0 * bad / total if total else 0.0)


def check(std, apps):
    sc = std["scim"]
    out = []
    for a in apps:
        who = a["app"]
        targets = {m["target"] for m in a["mappings"]}
        if sc["matching_attribute_required"] and not any(m.get("matching") for m in a["mappings"]):
            out.append(L.finding("SC-01", "HIGH", who, "no matching attribute, every cycle can create duplicates"))
        if a["scope"] != sc["scope"]:
            out.append(L.finding("SC-02", "HIGH", who, f"scope is '{a['scope']}', standard '{sc['scope']}'. Everyone in the directory is sent to the application"))
        if a.get("quarantine"):
            out.append(L.finding("SC-03", "HIGH", who, f"job is in {a['quarantine']['status']}: {a['quarantine']['reason']}"))
        if sc["active_mapping_required"] and "active" not in targets:
            out.append(L.finding("SC-04", "HIGH", who, "'active' is not mapped, so a disabled user stays enabled in the application"))
        total, bad, pct = rate(a["logSummary"])
        if pct >= sc["failure_rate_high_percent"]:
            out.append(L.finding("SC-05", "HIGH", who, f"{bad} of {total} operations failed ({pct:.0f}%), limit {sc['failure_rate_high_percent']}%"))
        elif pct >= sc["failure_rate_warn_percent"]:
            out.append(L.finding("SC-05", "MEDIUM", who, f"{bad} of {total} operations failed ({pct:.0f}%), warning at {sc['failure_rate_warn_percent']}%"))
        if sc["accidental_delete_threshold_required"] and not a.get("accidentalDeleteThreshold"):
            out.append(L.finding("SC-06", "MEDIUM", who, "no accidental deletion threshold"))
        if a["tokenAgeDays"] > sc["token_max_age_days"]:
            out.append(L.finding("SC-07", "MEDIUM", who, f"secret token is {a['tokenAgeDays']} days old, standard {sc['token_max_age_days']}"))
        if "externalId" not in targets:
            out.append(L.finding("SC-08", "LOW", who, "externalId is not mapped, matching cannot survive a rename"))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("standard")
    p.add_argument("provisioning")
    args = p.parse_args()
    std = L.load_json(args.standard)
    apps = L.load_json(args.provisioning)["apps"]
    rows = []
    for a in apps:
        s = a["logSummary"]
        total, bad, pct = rate(s)
        rows.append([a["app"], a["scope"], (a.get("quarantine") or {}).get("status", "Healthy"),
                     sum(v["Success"] for v in s.values()), bad, f"{pct:.0f}%"])
    L.print_table(["APP", "SCOPE", "STATE", "SUCCESS", "FAILED", "FAIL RATE"], rows)
    print()
    sys.exit(L.report(check(std, apps)))


if __name__ == "__main__":
    main()
