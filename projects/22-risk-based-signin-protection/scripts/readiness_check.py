#!/usr/bin/env python3
"""Check that users can self-remediate before a risk policy is enforced.

Usage: readiness_check.py STANDARD.json AUTH_METHODS.json
AUTH_METHODS.json holds the tenant settings and one row per user: ring, role, registered
authentication methods, whether SSPR is registered and whether the account is synced from
on-premises. Export it from the authentication methods registration report.

Checks:
  RD-01 users with no MFA method. At medium sign-in risk the policy asks for MFA they cannot give
  RD-02 synced users while password writeback is off. They cannot finish a secure password change
  RD-03 users with no SSPR registration. The user risk flow stops for them at high user risk
  RD-04 admins whose only methods are weak (SMS, voice, email)
  RD-05 a ring whose MFA or SSPR coverage is below the standard
Break-glass accounts are left out of the counts. Exit code 1 when anything is found.
"""
import argparse
import sys
from collections import defaultdict

from risklib import finding, load_json, print_table, report


def short(upns, n=3):
    upns = sorted(upns)
    names = ", ".join(u.split("@")[0] for u in upns[:n])
    return names + (f" and {len(upns) - n} more" if len(upns) > n else "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("standard")
    ap.add_argument("auth_methods")
    args = ap.parse_args()
    std, data = load_json(args.standard), load_json(args.auth_methods)
    rd, ring_names = std["readiness"], {r["ring"]: r["name"] for r in std["rings"]}
    users = [u for u in data["users"] if u["role"] != "breakglass"]
    f = []

    by_ring = defaultdict(list)
    for u in users:
        by_ring[u["ring"]].append(u)
    rows = []
    for ring in sorted(by_ring):
        group = by_ring[ring]
        mfa = sum(1 for u in group if u["methods"])
        sspr = sum(1 for u in group if u["sspr"])
        mfa_pct, sspr_pct = 100.0 * mfa / len(group), 100.0 * sspr / len(group)
        rows.append([f"{ring} {ring_names[ring]}", len(group), f"{mfa_pct:.0f}%", f"{sspr_pct:.0f}%"])
        no_mfa = [u["upn"] for u in group if not u["methods"]]
        no_sspr = [u["upn"] for u in group if not u["sspr"]]
        if no_mfa:
            f.append(finding("RD-01", "HIGH", f"ring {ring}", f"{len(no_mfa)} user(s) with no MFA method: {short(no_mfa)}"))
        if no_sspr:
            f.append(finding("RD-03", "MEDIUM", f"ring {ring}", f"{len(no_sspr)} user(s) with no SSPR registration: {short(no_sspr)}"))
        if mfa_pct < rd["min_mfa_registered_pct"]:
            f.append(finding("RD-05", "HIGH", f"ring {ring}", f"MFA coverage {mfa_pct:.0f}%, standard {rd['min_mfa_registered_pct']}%"))
        if sspr_pct < rd["min_sspr_registered_pct"]:
            f.append(finding("RD-05", "MEDIUM", f"ring {ring}", f"SSPR coverage {sspr_pct:.0f}%, standard {rd['min_sspr_registered_pct']}%"))

    synced = [u["upn"] for u in users if u["hybrid"]]
    if synced and not data["tenant"].get("password_writeback"):
        f.append(finding("RD-02", "HIGH", "tenant", f"{len(synced)} synced user(s) and password writeback is off, so a secure password change cannot complete"))
    weak = set(rd["weak_admin_methods"])
    weak_admins = [u["upn"] for u in users if u["role"] == "admin" and u["methods"] and set(u["methods"]) <= weak]
    if weak_admins:
        f.append(finding("RD-04", "MEDIUM", "admins", f"{len(weak_admins)} admin(s) rely on weak methods only: {short(weak_admins)}"))

    print_table(["RING", "USERS", "MFA", "SSPR"], rows)
    print()
    return report(f)


if __name__ == "__main__":
    sys.exit(main())
