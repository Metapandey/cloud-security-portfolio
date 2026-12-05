#!/usr/bin/env python3
"""Explain why sign-ins from blocked countries succeeded.

Usage: geofence_gap.py POLICIES.json LOCATIONS.json SIGNINS.json BASELINE.json
Exit code 1 when a sign-in succeeded for a reason that is not by design.

For each successful sign-in from a blocked country, every geofence policy (a block policy
that uses the blocked-countries location) is asked why it did not stop the sign-in. The
usual answers are a client app type that is not in scope, a report-only policy, an excluded
group or no policy at all.
"""
import argparse
from collections import defaultdict

from calib import (REPORT_ONLY, client_type, is_block, load_json, load_policies, print_table, short, why_not)

BY_DESIGN = {"USER_EXCLUDED"}
FIX = {
    "CLIENT_APP_NOT_IN_SCOPE": "set clientAppTypes to all on the geofence policy",
    "APP_NOT_IN_SCOPE": "include All cloud apps on the geofence policy",
    "REPORT_ONLY": "enforce the policy through the rollout rings",
    "USER_NOT_IN_SCOPE": "target All users, or the ring you are enforcing",
    "LOCATION_NOT_IN_SCOPE": "check the named location includes this country",
    "POLICY_DISABLED": "enable the policy or remove it",
    "NO_POLICY": "create the geofence policy (CA-18-01)",
    "USER_EXCLUDED": "by design: confirm it is the break-glass account and that it alerts",
}
PRIORITY = ["REPORT_ONLY", "CLIENT_APP_NOT_IN_SCOPE", "APP_NOT_IN_SCOPE", "USER_EXCLUDED",
            "USER_NOT_IN_SCOPE", "LOCATION_NOT_IN_SCOPE", "POLICY_DISABLED"]


def geofence_policies(policies, blocked_location):
    out = []
    for p in policies:
        loc = p.get("conditions", {}).get("locations") or {}
        if is_block(p) and (blocked_location in loc.get("includeLocations", []) or "All" in loc.get("includeLocations", [])):
            out.append(p)
    return out


def cause_for(sign_in, geo, locations):
    reasons = []
    for p in geo:
        r = why_not(p, sign_in, locations)
        if r is None:
            r = "REPORT_ONLY" if p.get("state") == REPORT_ONLY else "ENFORCED_MATCH"
        reasons.append((r, p))
    if not reasons:
        return "NO_POLICY", None
    for code in PRIORITY:
        for r, p in reasons:
            if r == code:
                return code, p
    return reasons[0][0], reasons[0][1]


def main():
    ap = argparse.ArgumentParser()
    for name in ("policies", "locations", "signins", "baseline"):
        ap.add_argument(name)
    args = ap.parse_args()
    policies, locations = load_policies(args.policies), load_json(args.locations)
    base = load_json(args.baseline)
    blocked = base["blocked_countries_location"]
    countries = next(l["countries"] for l in locations if l["id"] == blocked)
    geo = geofence_policies(policies, blocked)
    print(f"Blocked countries: {', '.join(countries)}")
    print("Geofence policies: " + (", ".join(f"{short(p)} ({p['state']}, clients: {','.join(p['conditions']['clientAppTypes'])})" for p in geo) or "none"))
    print()
    groups = defaultdict(lambda: {"count": 0, "users": set()})
    total = ok = 0
    for s in load_json(args.signins):
        if s["country"] not in countries:
            continue
        total += 1
        if s["result"] != "success":
            ok += 1
            continue
        cause, pol = cause_for(s, geo, locations)
        key = (cause, short(pol) if pol else "none", client_type(s["client"]))
        groups[key]["count"] += 1
        groups[key]["users"].add(s["upn"])
    rows, gaps = [], 0
    for (cause, pol, client), g in sorted(groups.items(), key=lambda kv: -kv[1]["count"]):
        if cause not in BY_DESIGN:
            gaps += g["count"]
        rows.append((g["count"], len(g["users"]), cause, pol, client, FIX[cause]))
    print(f"{total} sign-ins from blocked countries: {ok} were stopped, {total - ok} succeeded")
    print()
    if rows:
        print_table(rows, ["SUCCEEDED", "USERS", "WHY", "POLICY", "CLIENT TYPE", "FIX"])
    print(f"\n{gaps} succeeded sign-in(s) are a gap, {total - ok - gaps} are by design")
    return 1 if gaps else 0


if __name__ == "__main__":
    raise SystemExit(main())
