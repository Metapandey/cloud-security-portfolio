#!/usr/bin/env python3
"""Check a Conditional Access policy export for the mistakes that cause lockouts and gaps.

Usage: policy_lint.py POLICIES BASELINE.json [--today 2026-11-25]
POLICIES is a JSON export or a folder of rendered policy files.
Exit code 1 when any finding is raised.

Checks:
  CA-01  A policy does not exclude the break-glass group (critical when enforced)
  CA-02  A block policy with a location condition does not cover every client app type
  CA-03  A block policy with a location condition does not cover all cloud apps
  CA-04  Named user exclusions instead of an exception group
  CA-05  A policy has been in report-only for longer than the limit
  CA-06  The admin policy misses roles from the baseline
  CA-07  The admin policy is not enforced, so admins are not protected yet
"""
import argparse

from calib import (ENFORCED, REPORT_ONLY, finding, grants, is_block, load_json, load_policies, parse_day, print_findings,
                   severity_counts, sort_findings, today_or, users_block)

ALL_CLIENTS = {"browser", "mobileAppsAndDesktopClients", "exchangeActiveSync", "other"}


def lint(policies, base, today):
    out, bg = [], base["breakglass_group"]
    required = set(base["admin_roles"].values())
    for p in policies:
        name, state = p["displayName"], p.get("state")
        if state == "disabled":
            continue
        u = users_block(p)
        broad = "All" in u["includeUsers"] or u["includeRoles"] or u["includeGroups"]
        if broad and bg not in u["excludeGroups"]:
            sev = "CRITICAL" if state == ENFORCED else "MEDIUM"
            suffix = "" if state == ENFORCED else ", it will lock them out when enforced"
            out.append(finding("CA-01", sev, name, f"does not exclude the break-glass group{suffix}",
                               "add the break-glass group to excludeGroups"))
        cond = p.get("conditions", {})
        types = set(cond.get("clientAppTypes", ["all"]))
        if is_block(p) and cond.get("locations"):
            if "all" not in types and not ALL_CLIENTS <= types:
                missing = ", ".join(sorted(ALL_CLIENTS - types))
                out.append(finding("CA-02", "HIGH", name,
                                   f"location block ignores client app types: {missing}",
                                   "set clientAppTypes to all so apps and protocols are covered too"))
            apps = set(cond.get("applications", {}).get("includeApplications", []))
            if "All" not in apps:
                out.append(finding("CA-03", "HIGH", name, "location block covers only some cloud apps",
                                   "include All applications"))
        if u["excludeUsers"]:
            out.append(finding("CA-04", "MEDIUM", name, f"{len(u['excludeUsers'])} named user exclusion(s)",
                               "use the exception group with an owner and an expiry"))
        if state == REPORT_ONLY and p.get("modifiedDateTime"):
            age = (today - parse_day(p["modifiedDateTime"])).days
            if age > base["report_only_max_days"]:
                out.append(finding("CA-05", "MEDIUM", name,
                                   f"report-only for {age} days, limit {base['report_only_max_days']}",
                                   "decide: enforce through the rings, fix the cause, or remove it"))
        controls, strength, _ = grants(p)
        if u["includeRoles"] and (strength or controls) and not is_block(p):
            missing = [n for n, rid in base["admin_roles"].items() if rid not in u["includeRoles"]]
            if missing and len(u["includeRoles"] & required) >= 1:
                out.append(finding("CA-06", "HIGH", name, "admin roles not covered: " + ", ".join(missing),
                                   "add every role in the baseline"))
            if state != ENFORCED:
                out.append(finding("CA-07", "HIGH", name, "admin policy is not enforced, admins are not protected yet",
                                   "enforce after the rollout gate shows GO"))
    return sort_findings(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("policies")
    ap.add_argument("baseline")
    ap.add_argument("--today")
    args = ap.parse_args()
    findings = lint(load_policies(args.policies), load_json(args.baseline), today_or(args.today))
    if not findings:
        print("No findings.")
        return 0
    print_findings(findings)
    print(f"\n{len(findings)} finding(s): {severity_counts(findings)}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
