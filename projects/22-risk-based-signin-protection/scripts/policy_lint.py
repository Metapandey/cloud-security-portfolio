#!/usr/bin/env python3
"""Check Conditional Access policies that use risk conditions against the risk standard.

Usage: policy_lint.py STANDARD.json POLICIES [--today YYYY-MM-DD]
POLICIES is a folder of policy JSON files (the templates or a rendered build) or one JSON file
holding a list of policies exported from Microsoft Graph.

Checks:
  RP-01 a policy that targets all users does not exclude the break-glass group
  RP-02 a risk policy has sat in report-only longer than the standard allows
  RP-03 no enforced policy requires MFA at sign-in risk medium
  RP-04 password change is not paired with MFA under AND
  RP-05 no policy blocks admins at high risk
  RP-06 a policy blocks every user at risk with no way to self-remediate
  RP-07 low risk is included, which prompts users for noise
  RP-08 a risk policy does not cover all client app types
  RP-09 no policy handles high user risk for ordinary users
Exit code 1 when anything is found. Standard library only.
"""
import argparse
import glob
import os
import sys

from risklib import finding, load_json, parse_day, report, today_or


def load_policies(path):
    if os.path.isdir(path):
        out = []
        for f in sorted(glob.glob(os.path.join(path, "CA-22-*.json"))):
            out.append(load_json(f))
        return out
    return load_json(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("standard")
    ap.add_argument("policies")
    ap.add_argument("--today")
    args = ap.parse_args()
    std = load_json(args.standard)
    today = today_or(args.today)
    bg = {std["breakglass_group"], "{{BREAKGLASS_GROUP}}"}
    max_days = std["change_rules"]["report_only_max_days"]
    pols = load_policies(args.policies)
    # A folder holds templates, which start in report-only. A file is a tenant export, where only
    # enforced policies count as coverage.
    enforced_only = not os.path.isdir(args.policies)
    f = []

    def counts(p):
        return p["state"] == "enabled" or not enforced_only

    def risky(p):
        c = p["conditions"]
        return bool(c.get("signInRiskLevels") or c.get("userRiskLevels"))

    def admin_scoped(p):
        return bool(p["conditions"]["users"].get("includeRoles"))

    def blocks(p):
        return "block" in (p.get("grantControls") or {}).get("builtInControls", [])

    for p in pols:
        name, c = p["displayName"], p["conditions"]
        grant = p.get("grantControls") or {}
        controls = grant.get("builtInControls", [])
        if "All" in c["users"].get("includeUsers", []) and not (bg & set(c["users"].get("excludeGroups", []))):
            f.append(finding("RP-01", "HIGH", name, "targets all users and does not exclude the break-glass group"))
        if not risky(p):
            continue
        mod = p.get("modifiedDateTime")
        if p["state"] == "enabledForReportingButNotEnforced" and mod and (today - parse_day(mod)).days > max_days:
            f.append(finding("RP-02", "MEDIUM", name, f"in report-only for {(today - parse_day(mod)).days} days, standard {max_days}. Enforce it or remove it"))
        if "passwordChange" in controls and not ("mfa" in controls and grant.get("operator") == "AND"):
            f.append(finding("RP-04", "HIGH", name, "password change must be paired with MFA under AND, or Graph and the sign-in flow reject it"))
        if blocks(p) and not admin_scoped(p):
            f.append(finding("RP-06", "MEDIUM", name, "blocks every targeted user at risk, so each one needs an admin to unblock. Use MFA or password change instead"))
        if "low" in (c.get("signInRiskLevels") or []) + (c.get("userRiskLevels") or []):
            f.append(finding("RP-07", "LOW", name, "low risk is included. Expect prompts with little security value"))
        if c.get("clientAppTypes") != ["all"]:
            f.append(finding("RP-08", "MEDIUM", name, f"client app types are {c.get('clientAppTypes')}, so other clients skip the policy"))

    sign_mfa = [p for p in pols if "medium" in (p["conditions"].get("signInRiskLevels") or [])
                and "mfa" in (p.get("grantControls") or {}).get("builtInControls", []) and not admin_scoped(p) and counts(p)]
    if not sign_mfa:
        f.append(finding("RP-03", "HIGH", "tenant", "no enforced policy requires MFA at sign-in risk medium"))
    admin_block = [p for p in pols if admin_scoped(p) and blocks(p) and counts(p)] + \
                  [p for p in pols if counts(p) and "All" in p["conditions"]["users"].get("includeUsers", []) and blocks(p) and
                   "high" in ((p["conditions"].get("signInRiskLevels") or []) + (p["conditions"].get("userRiskLevels") or []))]
    if not admin_block:
        f.append(finding("RP-05", "HIGH", "tenant", "no policy blocks admins at high risk"))
    user_high = [p for p in pols if "high" in (p["conditions"].get("userRiskLevels") or []) and not admin_scoped(p) and counts(p)
                 and "passwordChange" in (p.get("grantControls") or {}).get("builtInControls", [])]
    if not user_high:
        f.append(finding("RP-09", "HIGH", "tenant", "no policy requires a secure password change at high user risk"))
    print(f"{len(pols)} polic(ies) read from {args.policies}")
    return report(f)


if __name__ == "__main__":
    sys.exit(main())
