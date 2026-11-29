#!/usr/bin/env python3
"""Check a cutover plan: owners, checks, rollbacks, order, window and the point of no return.

Usage: cutover_plan.py PLAN.json
Exit code 1 when any blocker is found.
"""
import sys

from modlib import load_json, report


def check(plan):
    findings, seen, clock, rollback_cost = [], [], 0, 0
    for step in plan["steps"]:
        sid = step["id"]
        if not step["owner"].strip():
            findings.append(("BLOCKER", sid, "no owner"))
        if not step["verify"].strip():
            findings.append(("BLOCKER", sid, "no verification"))
        if not step["rollback"].strip() and not step["point_of_no_return"]:
            findings.append(("BLOCKER", sid, "no rollback and not marked as the point of no return"))
        for dep in step["depends_on"]:
            if dep not in seen:
                findings.append(("BLOCKER", sid, f"depends on {dep}, which does not come earlier"))
        seen.append(sid)
        clock += step["minutes"]
        rollback_cost += step["rollback_minutes"]
        label = "point of no return" if step["point_of_no_return"] else f"rollback from here {rollback_cost} min"
        findings.append(("INFO", sid, f"done at minute {clock}, {label}"))
    if clock > plan["window_minutes"]:
        findings.append(("BLOCKER", "plan", f"{clock} minutes planned, window is {plan['window_minutes']}"))
    else:
        findings.append(("INFO", "plan", f"{clock} of {plan['window_minutes']} minutes used, {plan['window_minutes'] - clock} spare"))
    return findings


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    plan = load_json(argv[1])
    return report(check(plan), f"Cutover plan ({len(plan['steps'])} steps)")


if __name__ == "__main__":
    sys.exit(main(sys.argv))
