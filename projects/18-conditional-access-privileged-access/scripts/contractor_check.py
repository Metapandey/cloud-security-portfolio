#!/usr/bin/env python3
"""Check contractor accounts against the onboarding standard.

Usage: contractor_check.py CONTRACTORS.json BASELINE.json [--today 2026-11-25]
Exit code 1 when any finding is raised.

Checks:
  CT-01  No sponsor
  CT-02  No end date
  CT-03  End date passed and the account is still enabled
  CT-04  Engagement longer than the limit
  CT-05  Not in the contractors group, so the contractor policies do not apply
  CT-06  No MFA method registered
  CT-07  Personal device with no app protection, so desktop and mobile apps will be blocked
  CT-08  No sign-in for longer than the inactivity limit
"""
import argparse

from calib import finding, load_json, parse_day, print_findings, severity_counts, sort_findings, today_or


def check(people, base, today):
    cfg, group, out = base["contractor"], base["contractors_group"], []
    for c in people:
        who = c["upn"]
        if not c.get("sponsor"):
            out.append(finding("CT-01", "HIGH", who, "no sponsor", "name a sponsor who confirms the engagement"))
        end = c.get("endDate")
        if not end:
            out.append(finding("CT-02", "HIGH", who, "no end date", "set an end date at onboarding"))
        else:
            if parse_day(end) < today and c.get("accountEnabled"):
                out.append(finding("CT-03", "CRITICAL", who, f"ended {end} and the account is still enabled", "disable the account, then remove it after the retention period"))
            if (parse_day(end) - parse_day(c["startDate"])).days > cfg["max_engagement_days"]:
                out.append(finding("CT-04", "LOW", who, f"engagement longer than {cfg['max_engagement_days']} days", "renew through the sponsor instead of one long end date"))
        if group not in c.get("groups", []):
            out.append(finding("CT-05", "HIGH", who, "not in the contractors group, contractor policies do not apply", "add the account to the group"))
        if not c.get("mfaRegistered"):
            out.append(finding("CT-06", "MEDIUM", who, "no MFA method registered", "issue a Temporary Access Pass and register a method"))
        if c.get("device") == "byod" and not c.get("appProtection"):
            out.append(finding("CT-07", "MEDIUM", who, "personal device without app protection: browser only", "enrol the app protection policy, or accept browser only"))
        if c.get("lastSignIn") and (today - parse_day(c["lastSignIn"])).days > cfg["inactive_days"] and c.get("accountEnabled"):
            out.append(finding("CT-08", "LOW", who, f"no sign-in since {c['lastSignIn']}", "confirm with the sponsor, then disable"))
    return sort_findings(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("contractors")
    ap.add_argument("baseline")
    ap.add_argument("--today")
    args = ap.parse_args()
    findings = check(load_json(args.contractors), load_json(args.baseline), today_or(args.today))
    if not findings:
        print("No findings.")
        return 0
    print_findings(findings)
    print(f"\n{len(findings)} finding(s): {severity_counts(findings)}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
