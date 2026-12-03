#!/usr/bin/env python3
"""Replay sign-in scenarios against an exported Conditional Access policy set.

Usage:
  ca_whatif.py POLICIES.json SCENARIOS.json

It shows, for each scenario, what happens today (enabled policies only) and what would happen
once every report-only policy is enforced, and compares the second result with the outcome you
expect. It is a planning aid for the report-only stage. It supports the conditions used in this
project (users, groups, roles, guests, apps, user actions, client apps, device compliance filter,
trusted locations, sign-in risk). The real What If tool in Entra is the final word.

Exit code 0 when every scenario ends where you expect, 1 otherwise, 2 on bad usage.
"""
import argparse
import sys

from ztlib import ENFORCED, REPORT_ONLY, grant_controls, load_json, policy_users, print_table

PHISHING_RESISTANT = "00000000-0000-0000-0000-000000000004"


def user_in_scope(p, user):
    inc_u, exc_u, inc_g, exc_g, inc_r, exc_r, guests = policy_users(p)
    groups, roles = set(user["groups"]), set(user["roles"])
    if user["id"] in exc_u or groups & exc_g or roles & exc_r:
        return False
    return ("All" in inc_u or user["id"] in inc_u or bool(groups & inc_g) or bool(roles & inc_r)
            or (bool(guests) and user["type"] == "guest"))


def conditions_match(p, s):
    c = p["conditions"]
    apps = c.get("applications", {})
    if apps.get("includeUserActions"):
        if s["app"] not in apps["includeUserActions"]:
            return False
    else:
        if s["app"].startswith("urn:user:"):
            return False
        inc, exc = apps.get("includeApplications", []), apps.get("excludeApplications", [])
        if s["app"] in exc or not ("All" in inc or s["app"] in inc):
            return False
    types = c.get("clientAppTypes", ["all"])
    if "all" not in types and s["clientApp"] not in types:
        return False
    risk = c.get("signInRiskLevels")
    if risk and s["signInRisk"] not in risk:
        return False
    dev = c.get("devices", {}).get("deviceFilter")
    if dev and "isCompliant -eq True" in dev["rule"]:
        compliant = s["device"] == "compliant"
        if (dev["mode"] == "include") != compliant:
            return False
    loc = c.get("locations")
    if loc and "AllTrusted" in loc.get("excludeLocations", []) and s["location"] == "trusted":
        return False
    return True


def evaluate(policies, s, states):
    """Return ('ALLOW' or 'BLOCK', requirement text, names of policies that applied)."""
    reqs, names, blocked_by = [], [], None
    for p in policies:
        if p["state"] not in states or not user_in_scope(p, s["user"]) or not conditions_match(p, s):
            continue
        names.append(p["displayName"].split(" ")[0])
        controls, strength, _ = grant_controls(p)
        if "block" in controls:
            blocked_by = blocked_by or p["displayName"].split(" ")[0] + " block"
            continue
        if strength == PHISHING_RESISTANT:
            reqs.append("FIDO2")
            if not s.get("fido2", False):
                blocked_by = blocked_by or "needs a FIDO2 key"
        elif strength or "mfa" in controls:
            reqs.append("MFA")
        if "compliantDevice" in controls:
            reqs.append("compliant device")
            if s["device"] != "compliant":
                blocked_by = blocked_by or "device not compliant"
        sess = p.get("sessionControls") or {}
        if sess.get("applicationEnforcedRestrictions", {}).get("isEnabled"):
            reqs.append("limited web session")
    if blocked_by:
        return "BLOCK", blocked_by, names
    return "ALLOW", ", ".join(dict.fromkeys(reqs)) or "no extra control", names


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("policies")
    ap.add_argument("scenarios")
    args = ap.parse_args()
    policies = load_json(args.policies)
    scenarios = load_json(args.scenarios)

    rows, bad = [], []
    for s in scenarios:
        now, now_why, _ = evaluate(policies, s, {ENFORCED})
        then, then_why, names = evaluate(policies, s, {ENFORCED, REPORT_ONLY})
        expect = s["expected"].upper()
        mark = "ok" if then == expect else "MISMATCH"
        if mark != "ok":
            bad.append(s["name"])
        change = "same" if (now, now_why) == (then, then_why) else "changes"
        rows.append((s["name"], f"{now}: {now_why}", f"{then}: {then_why}", change, expect, mark))
    print_table(rows, ["SCENARIO", "TODAY", "WHEN REPORT-ONLY IS ENFORCED", "CHANGE", "EXPECTED", "RESULT"])
    print(f"\n{len(scenarios)} scenarios, {len(bad)} mismatch(es)")
    for name in bad:
        print(f"  MISMATCH: {name}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
