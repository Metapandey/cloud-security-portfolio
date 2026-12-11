#!/usr/bin/env python3
"""Audit B2B guest settings and cross-tenant access against the standard.

Usage:
  b2b_audit.py STANDARD CROSS_TENANT [--today YYYY-MM-DD]

Checks GB-01 to GB-08. Exit code 1 when anything is found, 0 when clean.
Standard library only. Reads an export, calls nothing.
"""
import argparse
import sys

import ssolib as L


def audit(std, d, today):
    b = std["b2b"]
    t = d["tenant"]
    out = []
    if t["allowInvitesFrom"] != b["invite_setting"]:
        sev = "HIGH" if t["allowInvitesFrom"] == "everyone" else "MEDIUM"
        out.append(L.finding("GB-01", sev, "tenant", f"invites allowed from '{t['allowInvitesFrom']}', standard '{b['invite_setting']}'"))
    if t["guestUserRole"] != b["guest_role"]:
        sev = "HIGH" if t["guestUserRole"] == "member" else "MEDIUM"
        out.append(L.finding("GB-02", sev, "tenant", f"guest role is '{t['guestUserRole']}', standard '{b['guest_role']}'"))
    di = d["defaultInbound"]
    if b["default_inbound"] == "blocked" and (di["users"] == "allowed" or di["apps"] == "allowed") and t["domainRestriction"] == "none":
        out.append(L.finding("GB-03", "HIGH", "default policy", "inbound B2B is open to every organisation and every application, with no domain allow list"))
    for p in d["partners"]:
        if b["partner_apps_must_be_named"] and p["apps"] == "all":
            out.append(L.finding("GB-04", "MEDIUM", p["name"], "partner can reach all applications, name the applications instead"))
        idle = L.days_between(today, L.parse_day(p["lastGuestSignIn"]))
        if idle > b["partner_stale_days"]:
            out.append(L.finding("GB-07", "LOW", p["name"], f"no guest sign-in for {idle} days, standard {b['partner_stale_days']}. Remove the partner policy"))
    for a in d["apps"]:
        if b["guest_conditional_access_required"] and a["guests"] > 0 and not a["guestCaPolicy"]:
            out.append(L.finding("GB-05", "HIGH" if a["sensitive"] else "MEDIUM", a["name"], f"{a['guests']} guest(s) and no Conditional Access policy for guests"))
        if b["terms_of_use_for_sensitive_apps"] and a["sensitive"] and a["guests"] > 0 and not a["termsOfUse"]:
            out.append(L.finding("GB-06", "MEDIUM", a["name"], f"{a['guests']} guest(s) on a sensitive application with no terms of use"))
    known = {p["domain"] for p in d["partners"]}
    for g in d["guestDomains"]:
        if g["domain"] not in known:
            out.append(L.finding("GB-08", "MEDIUM", g["domain"], f"{g['guests']} guest(s) from a domain with no partner policy"))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("standard")
    p.add_argument("cross_tenant")
    p.add_argument("--today")
    args = p.parse_args()
    sys.exit(L.report(audit(L.load_json(args.standard), L.load_json(args.cross_tenant), L.today_or(args.today))))


if __name__ == "__main__":
    main()
