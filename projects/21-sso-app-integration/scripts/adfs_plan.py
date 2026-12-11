#!/usr/bin/env python3
"""Sort an AD FS relying party export into migration waves.

Usage:
  adfs_plan.py STANDARD RELYING_PARTIES [--today YYYY-MM-DD] [--json]

Statuses: RETIRE (no use), READY (standard claims only), WORK (a claim rule has no direct
equivalent), BLOCKED (protocol Entra ID does not offer for the application).
Exit code 0 always, this is a plan and not a gate. Standard library only.
"""
import argparse
import json

import ssolib as L

ORDER = {"READY": 0, "WORK": 1, "BLOCKED": 2, "RETIRE": 3}
NEEDS_WORK = {"sql-attribute-store", "custom-script"}


def classify(std, rp, today):
    cfg = std["adfs"]
    eq = cfg["rule_equivalents"]
    idle = L.days_between(today, L.parse_day(rp["lastSignIn"]))
    notes = []
    if idle > cfg["retire_if_no_sign_in_days"] and rp["signIns30d"] == 0:
        return "RETIRE", "-", f"no sign-in for {idle} days, confirm with {rp['owner']} and switch off"
    if rp["protocol"] in cfg["unsupported_protocols"]:
        return "BLOCKED", "4", f"WS-Federation is not offered for custom applications in Entra ID, the application must move to SAML or OIDC"
    work = [r for r in rp["claimRules"] if r in NEEDS_WORK]
    for r in rp["claimRules"]:
        if r != "ldap-attributes":
            notes.append(f"{r}: {eq[r]}")
    if rp.get("tokenEncryption"):
        notes.append("token encryption: upload the application's certificate for SAML token encryption")
    if work:
        return "WORK", "3", "; ".join(notes)
    wave = "1" if rp["uniqueUsers30d"] < cfg["pilot_user_limit"] else "2"
    return "READY", wave, "; ".join(notes) or "attribute claims only"


def plan(std, rps, today):
    rows = []
    for rp in rps:
        status, wave, note = classify(std, rp, today)
        rows.append({"app": rp["name"], "status": status, "wave": wave, "users": rp["uniqueUsers30d"],
                     "protocol": rp["protocol"], "note": note})
    rows.sort(key=lambda r: (r["wave"] if r["wave"] != "-" else "9", -r["users"], r["app"]))
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("standard")
    p.add_argument("relying_parties")
    p.add_argument("--today")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    std = L.load_json(args.standard)
    rows = plan(std, L.load_json(args.relying_parties)["relyingParties"], L.today_or(args.today))
    if args.json:
        print(json.dumps(rows, indent=2))
        return
    L.print_table(["APP", "STATUS", "WAVE", "USERS", "PROTOCOL", "NOTE"],
                  [[r["app"], r["status"], r["wave"], r["users"], r["protocol"], r["note"]] for r in rows])
    print()
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in ORDER}
    print(", ".join(f"{n} {s.lower()}" for s, n in counts.items() if n))
    for w, text in std["adfs"]["waves"].items():
        print(f"wave {w}: {sum(1 for r in rows if r['wave'] == w)} app(s), {text}")


if __name__ == "__main__":
    main()
