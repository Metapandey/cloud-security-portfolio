#!/usr/bin/env python3
"""Turn an HR feed into a joiner, mover and leaver plan, one row per event.

Usage:
  jml_plan.py STANDARD HR_FEED_CSV USERS ASSIGNMENTS [--today YYYY-MM-DD] [--emit DIR]

Status per row:
  READY    all the facts are there, the listed actions can run
  LATE     a leaver whose account is still enabled after the leave date, run it today
  BLOCKED  a joiner or mover that cannot be set up until the HR record is fixed
  HOLD     a mover whose manager role must be handed over before the move
  DONE     a leaver with nothing left to remove

A leaver is never put on hold. Disabling and removing access wait for nothing. Owned groups and
direct reports only block the final delete, and the note says so.
--emit writes one JSON task list per READY or LATE row. Nothing is sent anywhere.
Exit code 1 when any row is BLOCKED, HOLD or LATE. Standard library only.
"""
import argparse
import json
import os
import re
import sys

import lifelib as L


def plan_joiner(row, standard, users, ux, today):
    persona = row["worker_type"].strip().lower()
    pers = standard["personas"].get(persona)
    if not pers or persona == "guest":
        return "BLOCKED", f"unknown worker type '{row['worker_type']}'", []
    field = {"manager": "manager", "department": "department", "end_date": "end_date"}
    missing = [name for name in pers["required"] if not row.get(field.get(name, name), "").strip()]
    if missing:
        return "BLOCKED", "HR record has no " + " or ".join(missing), []
    mgr = ux.get(row["manager"].lower())
    if not mgr or not mgr["accountEnabled"]:
        return "BLOCKED", f"manager {row['manager']} not found or disabled", []
    start = L.parse_day(row["effective_date"])
    if persona == "contractor":
        term = L.days_between(L.parse_day(row["end_date"]), start)
        if pers["max_term_days"] and term > pers["max_term_days"]:
            return "BLOCKED", f"contractor term {term} days, standard {pers['max_term_days']}", []
    dept_pkg = standard["department_packages"].get(row["department"])
    packages = [pers["baseline_package"]] + ([dept_pkg] if dept_pkg else [])
    j = standard["joiner"]
    tasks = [
        (L.add_days(start, -j["prehire_days"]), "Create the account from the HR record, disabled, with manager, department and dates"),
        (L.add_days(start, -j["prehire_days"]), f"Send a Temporary Access Pass to the manager (lifetime {j['tap_lifetime_minutes']} minutes)"),
        (start, "Enable the account on the start date"),
        (start, "Packages assigned by rule: " + ", ".join(packages)),
    ]
    note = "baseline and " + (f"{dept_pkg} by rule" if dept_pkg else f"no department package for {row['department']}, baseline only")
    return "READY", note, tasks


def plan_mover(row, standard, users, ux, assignments, today):
    u = ux.get(row["upn"].lower())
    if not u:
        return "BLOCKED", "account not in the directory", []
    reports = L.direct_reports(users, u["upn"])
    move = L.parse_day(row["effective_date"])
    grace = standard["mover"]["department_package_grace_days"]
    old_pkg = standard["department_packages"].get(row["department"])
    new_pkg = standard["department_packages"].get(row["new_department"])
    held = L.delivered(assignments, u["upn"])
    pk = L.package_index(standard)
    reapprove = sorted(a["package"] for a in held if pk.get(a["package"], {}).get("kind") in standard["mover"]["reapproval_kinds"])
    if reports:
        return "HOLD", f"{len(reports)} direct report(s), name their new manager before the move", []
    tasks = []
    notes = []
    if new_pkg:
        tasks.append((move, f"New department package {new_pkg} assigned by rule"))
        notes.append(f"{new_pkg} by rule")
    else:
        notes.append(f"no package for {row['new_department']}, baseline only")
    if old_pkg and any(a["package"] == old_pkg for a in held):
        due = L.add_days(move, grace)
        tasks.append((due, f"Remove {old_pkg} (grace {grace} days)"))
        if due < today:
            notes.append(f"{old_pkg} is {L.days_between(today, due)} day(s) past its grace period, remove it now")
        else:
            notes.append(f"{old_pkg} ends {due}")
    if reapprove:
        tasks.append((move, "Ask the new manager to re-approve: " + ", ".join(reapprove)))
        notes.append("re-approve " + ", ".join(reapprove))
    tasks.append((move, "Notify the new manager of the move"))
    return "READY", "; ".join(notes), tasks


def plan_leaver(row, standard, users, ux, assignments, today):
    u = ux.get(row["upn"].lower())
    if not u:
        return "BLOCKED", "account not in the directory", []
    lv = standard["leaver"]
    leave = L.parse_day(row["effective_date"])
    held = L.delivered(assignments, u["upn"])
    lic_due = L.add_days(leave, lv["licence_removal_days"])
    del_due = L.add_days(leave, lv["delete_after_days"])
    if not u["accountEnabled"] and not held:
        return "DONE", f"disabled, no packages left. Licences go {lic_due}, delete {del_due}", []
    tasks = [
        (leave, "Disable the account"),
        (leave, "Revoke all refresh tokens"),
        (leave, "Cancel pending access package requests"),
        (leave, "Remove all access package assignments" + (f" ({len(held)} held)" if held else "")),
        (leave, "Remove from all groups and Teams"),
    ]
    notes = []
    for role in u.get("directoryRoles", []):
        tasks.append((leave, f"Remove {role} through PIM (project 19)"))
        notes.append(f"holds {role}")
    tasks.append((lic_due, "Remove all licences"))
    blockers = []
    if u.get("owns"):
        blockers.append("owns " + ", ".join(u["owns"]))
    reports = L.direct_reports(users, u["upn"])
    if reports:
        blockers.append(f"{len(reports)} direct report(s)")
    if blockers:
        notes.append("before delete: transfer " + " and ".join(blockers))
    tasks.append((del_due, "Delete the account"))
    if u["accountEnabled"] and leave < today:
        status = "LATE"
        notes.insert(0, f"still enabled {L.days_between(today, leave)} day(s) after the leave date, run today")
    else:
        status = "READY"
        notes.insert(0, f"disable on {leave}")
    return status, "; ".join(notes), tasks


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("standard")
    ap.add_argument("hr_feed")
    ap.add_argument("users")
    ap.add_argument("assignments")
    ap.add_argument("--today")
    ap.add_argument("--emit", metavar="DIR")
    args = ap.parse_args(argv)

    standard = L.load_json(args.standard)
    users = L.load_json(args.users)
    assignments = L.load_json(args.assignments)
    today = L.today_or(args.today)
    ux = L.user_index(users)

    rows = []
    for r in L.load_csv(args.hr_feed):
        ev = r["event"].strip().lower()
        if ev == "joiner":
            status, note, tasks = plan_joiner(r, standard, users, ux, today)
        elif ev == "mover":
            status, note, tasks = plan_mover(r, standard, users, ux, assignments, today)
        elif ev == "leaver":
            status, note, tasks = plan_leaver(r, standard, users, ux, assignments, today)
        else:
            status, note, tasks = "BLOCKED", f"unknown event '{r['event']}'", []
        rows.append((r["effective_date"], ev, r["upn"], status, note, tasks))
    rows.sort(key=lambda x: (x[0], x[1], x[2]))

    L.print_table(["DATE", "EVENT", "USER", "STATUS", "NOTE"], [r[:5] for r in rows])
    counts = {}
    for r in rows:
        counts[r[3]] = counts.get(r[3], 0) + 1
    order = ["READY", "LATE", "BLOCKED", "HOLD", "DONE"]
    print("\n" + ", ".join(f"{counts[s]} {s.lower()}" for s in order if s in counts))

    if args.emit:
        os.makedirs(args.emit, exist_ok=True)
        n = 0
        for date_, ev, upn, status, note, tasks in rows:
            if status not in ("READY", "LATE"):
                continue
            n += 1
            body = {"event": ev, "user": upn, "status": status, "note": note,
                    "tasks": [{"order": i, "due": str(d), "task": t} for i, (d, t) in enumerate(tasks, 1)]}
            name = f"{n:02d}-{ev}-{slug(upn.split('@')[0])}.json"
            with open(os.path.join(args.emit, name), "w", encoding="utf-8") as fh:
                json.dump(body, fh, indent=2)
                fh.write("\n")
        print(f"wrote {n} task list(s) to {args.emit}")
    return 1 if any(r[3] in ("BLOCKED", "HOLD", "LATE") for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
