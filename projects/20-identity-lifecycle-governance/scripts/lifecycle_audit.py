#!/usr/bin/env python3
"""Audit a directory export against the lifecycle standard.

Usage:
  lifecycle_audit.py STANDARD USERS ASSIGNMENTS REVIEWS [--today YYYY-MM-DD] [--json]

Checks LG-01 to LG-12. Exit code 1 when anything is found, 0 when clean.
Standard library only. Reads exports, calls nothing.
"""
import argparse
import json
import sys

import lifelib as L


def audit(standard, users, assignments, reviews, today):
    pk = L.package_index(standard)
    ux = L.user_index(users)
    lv = standard["leaver"]
    out = []

    held = {}
    for a in L.delivered(assignments):
        held.setdefault(a["user"].lower(), []).append(a)

    for u in users:
        who = u["upn"]
        persona = L.persona_of(u)
        mine = held.get(who.lower(), [])
        leave = L.parse_day(u["leaveDate"]) if u.get("leaveDate") else None
        gone = leave is not None and L.days_between(today, leave) > lv["disable_sla_days"]

        # LG-01 leaver still enabled
        if gone and u["accountEnabled"]:
            late = L.days_between(today, leave)
            detail = f"still enabled {late} days after the leave date {leave}"
            sev = "HIGH"
            if u.get("lastSignIn") and L.parse_day(u["lastSignIn"]) > leave:
                sev = "CRITICAL"
                detail += f", last sign-in {u['lastSignIn']} is after it"
            out.append(L.finding("LG-01", sev, who, detail))

        # LG-02 leaver still holds access packages
        if gone and mine:
            out.append(L.finding("LG-02", "HIGH", who,
                                 f"left on {leave} and still holds {len(mine)} access package assignment(s): "
                                 + ", ".join(sorted(a["package"] for a in mine))))

        # LG-12 disabled leaver still licensed after the retention window
        if leave and not u["accountEnabled"] and u.get("licensed") and L.days_between(today, leave) > lv["licence_removal_days"]:
            out.append(L.finding("LG-12", "LOW", who,
                                 f"disabled leaver still licensed {L.days_between(today, leave)} days after the leave date, standard {lv['licence_removal_days']}"))

        if not u["accountEnabled"]:
            continue

        # LG-03 mover still holds the old department package
        changed = L.parse_day(u["departmentChangedOn"]) if u.get("departmentChangedOn") else None
        for a in mine:
            p = pk.get(a["package"])
            if p and p["kind"] == "department" and p["department"] != u.get("department"):
                age = L.days_between(today, changed) if changed else None
                grace = standard["mover"]["department_package_grace_days"]
                if age is None or age > grace:
                    since = f"{age} days after the move" if age is not None else "move date unknown"
                    out.append(L.finding("LG-03", "MEDIUM", who,
                                         f"moved to {u.get('department')} and still holds {a['package']} ({since}, grace {grace})"))

        # LG-04 contractor end date and term
        if persona == "contractor":
            limit = standard["personas"]["contractor"]["max_term_days"]
            if not u.get("leaveDate"):
                out.append(L.finding("LG-04", "HIGH", who, "contractor has no end date"))
            elif u.get("hireDate"):
                term = L.days_between(L.parse_day(u["leaveDate"]), L.parse_day(u["hireDate"]))
                if limit and term > limit:
                    out.append(L.finding("LG-04", "MEDIUM", who, f"contractor term is {term} days, standard {limit}"))

        # LG-05 to LG-06 guests
        if persona == "guest":
            gs = standard["personas"]["guest"]
            if not u.get("sponsor"):
                out.append(L.finding("LG-05", "MEDIUM", who, "guest has no sponsor"))
            if u.get("invitation") == "PendingAcceptance":
                age = L.days_between(today, L.parse_day(u["created"]))
                if age > gs["max_pending_invitation_days"]:
                    out.append(L.finding("LG-06", "LOW", who,
                                         f"invitation pending for {age} days, standard {gs['max_pending_invitation_days']}"))
            else:
                last = u.get("lastSignIn")
                if last:
                    idle = L.days_between(today, L.parse_day(last))
                    if idle > gs["max_inactive_days"]:
                        out.append(L.finding("LG-06", "MEDIUM", who, f"guest inactive for {idle} days, standard {gs['max_inactive_days']}"))
                else:
                    age = L.days_between(today, L.parse_day(u["created"]))
                    if age > gs["max_inactive_days"]:
                        out.append(L.finding("LG-06", "MEDIUM", who, f"guest never signed in, created {age} days ago"))

        # LG-07 member without a manager
        if persona != "guest" and not u.get("manager") and u.get("title") not in standard["manager_exempt_titles"]:
            out.append(L.finding("LG-07", "MEDIUM", who, "account has no manager, so reviews and approvals have nobody to ask"))

        # LG-08 separation of duties
        ids = {a["package"] for a in mine}
        for pid in sorted(ids):
            for other in pk.get(pid, {}).get("incompatible_with", []):
                if other in ids and pid < other:
                    out.append(L.finding("LG-08", "HIGH", who, f"holds incompatible packages {pid} and {other}"))

    # LG-09 expiry on assignments
    for a in L.delivered(assignments):
        p = pk.get(a["package"])
        if not p or not p["expiry_days"]:
            continue
        if not a.get("expiresOn"):
            out.append(L.finding("LG-09", "MEDIUM", a["user"], f"{a['package']} has no end date, standard {p['expiry_days']} days"))
        else:
            span = L.days_between(L.parse_day(a["expiresOn"]), L.parse_day(a["assignedOn"]))
            if span > p["expiry_days"]:
                out.append(L.finding("LG-09", "MEDIUM", a["user"], f"{a['package']} runs {span} days, standard {p['expiry_days']}"))

    # LG-10 reviews
    rv = {r["package"]: r for r in reviews}
    in_use = {a["package"] for a in L.delivered(assignments)}
    for pid in sorted(in_use):
        p = pk.get(pid)
        if not p:
            continue
        r = rv.get(pid)
        if not r:
            out.append(L.finding("LG-10", "MEDIUM", pid, "no access review"))
            continue
        age = L.days_between(today, L.parse_day(r["lastCompleted"]))
        if age > p["review_days"]:
            out.append(L.finding("LG-10", "MEDIUM", pid, f"last review {age} days ago, frequency {p['review_days']}"))
        if r.get("completionPercent", 100) < 80:
            out.append(L.finding("LG-10", "LOW", pid,
                                 f"last review only {r['completionPercent']}% decided, {r['decisionsPending']} left"))

    # LG-11 assignments for accounts that are not in the directory
    for a in L.delivered(assignments):
        if a["user"].lower() not in ux:
            out.append(L.finding("LG-11", "MEDIUM", a["user"], f"{a['package']} assigned to an account that is not in the directory"))

    return L.sort_findings(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("standard")
    ap.add_argument("users")
    ap.add_argument("assignments")
    ap.add_argument("reviews")
    ap.add_argument("--today")
    ap.add_argument("--json", action="store_true", help="print findings as JSON")
    args = ap.parse_args(argv)

    findings = audit(L.load_json(args.standard), L.load_json(args.users), L.load_json(args.assignments),
                     L.load_json(args.reviews), L.today_or(args.today))
    if args.json:
        print(json.dumps(findings, indent=2))
    elif not findings:
        print("no findings")
    else:
        L.print_table(["SEVERITY", "CHECK", "TARGET", "DETAIL"],
                      [(f["severity"], f["id"], f["target"], f["detail"]) for f in findings])
        print(f"\n{len(findings)} finding(s): {L.severity_counts(findings)}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
