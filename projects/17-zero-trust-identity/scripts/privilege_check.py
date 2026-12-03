#!/usr/bin/env python3
"""Check privileged role assignments and admin accounts against the Zero Trust baseline.

Usage:
  privilege_check.py ROLE_ASSIGNMENTS.json USERS.json BASELINE.json

ROLE_ASSIGNMENTS.json: list of {principal, role, assignmentType (active or eligible), endDateTime}.
  endDateTime null on an active assignment means it never expires.
USERS.json: list of {upn, accountType (employee, admin, breakGlass), onPremisesSyncEnabled, hasMailbox}.

Checks
  ZT-12  More Global Administrators (active or eligible) than the baseline allows
  ZT-13  Permanent active assignment that is not a break-glass account
  ZT-14  Privileged role held by an account that is not a dedicated admin account
  ZT-15  Admin account synchronised from on-premises, so on-premises compromise reaches the cloud
  ZT-16  Admin account has a mailbox, which invites daily use and phishing
  ZT-17  Number of break-glass accounts differs from the baseline

Exit code 0 when clean, 1 when any finding is reported, 2 on bad usage.
"""
import argparse
import sys

from ztlib import finding, load_json, print_findings, severity_counts, sort_findings


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("roles")
    ap.add_argument("users")
    ap.add_argument("baseline")
    args = ap.parse_args()
    roles = load_json(args.roles)
    users = {u["upn"]: u for u in load_json(args.users)}
    cfg = load_json(args.baseline)["privilege"]
    bg_expected = load_json(args.baseline)["breakGlass"]["accounts"]
    out = []

    ga = sorted({r["principal"] for r in roles if r["role"] == "Global Administrator"})
    if len(ga) > cfg["maxGlobalAdmins"]:
        out.append(finding("ZT-12", "HIGH", "Global Administrator", f"{len(ga)} principals hold the role, baseline allows {cfg['maxGlobalAdmins']}",
                           "Move day to day work to narrower roles and make the rest eligible."))

    permanent_allowed = set(cfg["allowedPermanentPrincipals"])
    for r in roles:
        if r["assignmentType"] == "active" and r["endDateTime"] is None and r["principal"] not in permanent_allowed:
            sev = "CRITICAL" if r["role"] == "Global Administrator" else "HIGH"
            out.append(finding("ZT-13", sev, r["principal"], f"permanent active {r['role']}", "Make it eligible with approval, a justification and a short activation window."))

    for who in sorted({r["principal"] for r in roles}):
        user = users.get(who)
        if user is None:
            out.append(finding("ZT-14", "MEDIUM", who, "role holder not found in the user export", "Check whether the principal is a group or a deleted account."))
            continue
        if user["accountType"] == "employee":
            out.append(finding("ZT-14", "HIGH", who, "holds " + ", ".join(sorted({r['role'] for r in roles if r['principal'] == who})) + " on a day to day account", "Create a separate cloud-only admin account and remove the roles from this one."))
        if user["accountType"] == "admin":
            if cfg["requireCloudOnlyAdmins"] and user["onPremisesSyncEnabled"]:
                out.append(finding("ZT-15", "HIGH", who, "admin account is synchronised from on-premises", "Replace it with a cloud-only account."))
            if user["hasMailbox"]:
                out.append(finding("ZT-16", "LOW", who, "admin account has a mailbox", "Remove the mailbox and the productivity licence."))

    bg = [u for u in users.values() if u["accountType"] == "breakGlass"]
    if len(bg) != bg_expected:
        out.append(finding("ZT-17", "MEDIUM", "break-glass accounts", f"{len(bg)} accounts, baseline expects {bg_expected}",
                           "Keep exactly the planned number, each with its own credential held by a different person."))

    out = sort_findings(out)
    if out:
        print_findings(out)
        print(f"\n{len(out)} findings: {severity_counts(out)}")
    else:
        print("No findings.")
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main())
