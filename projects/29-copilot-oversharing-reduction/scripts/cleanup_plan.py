#!/usr/bin/env python3
"""Turn the assessment into a prioritised cleanup plan, in waves, with owners, effort and the score after.

Usage, from the project folder:
    cleanup_plan.py STANDARD INVENTORY.csv [--markdown FILE] [--csv FILE]

Waves come from the standard:
    W0       hide Critical and High sites from Copilot with Restricted Content Discovery (the interim step); OneDrive
             does not support it, so those get their Anyone links removed instead
    W1 to W3 fix Critical, High and Medium sites, every action each site needs
    Monitor  Low sites are watched, except that any Anyone link on a site with sensitive items is removed in W1
Effort is in person days from the standard and is a planning figure, not a promise. The score after is the
site scored again with the permanent fixes applied. The markdown file is the one to hand to the client.
Standard library only.
"""
import argparse
import csv
import sys

import exposure as ex


def build_plan(std, rows):
    after = {r["site_url"]: r for r in ex.fixed_inventory(std, rows)}
    items = []
    for r in rows:
        s = ex.score_site(std, r)
        tier = s["tier"]
        ids = ex.applicable_actions(std, r)
        a_after = ex.score_site(std, after[r["site_url"]])
        if tier in std["fix"]["tiers"]:
            wave = {"Critical": "W1", "High": "W2", "Medium": "W3"}[tier]
            do = ids
        elif "A1" in std["fix"]["alwaysActions"] and "A1" in ids:
            wave, do = "W1", ["A1"]
        else:
            wave, do = "Monitor", []
        effort = sum(ex.action_by_id(std, i)["effortDays"] for i in do)
        items.append({"wave": wave, "site": r["site_name"], "url": r["site_url"], "tier": tier, "score": s["score"],
                      "actions": do, "effort": effort, "owner": r["owner"] or "IT lead",
                      "after": a_after["score"], "after_tier": a_after["tier"]})
        if tier in std["interim"]["tiers"]:
            if r["workload"] in std["interim"]["workloads"]:
                w0, w0_effort = ["RCD"], std["interim"]["effortDays"]
            else:
                w0 = [std["interim"]["fallbackAction"]]
                w0_effort = ex.action_by_id(std, w0[0])["effortDays"]
            w0_after = ex.score_site(std, ex.interim_inventory(std, [r])[0])["score"]
            items.append({"wave": "W0", "site": r["site_name"], "url": r["site_url"], "tier": tier, "score": s["score"],
                          "actions": w0, "effort": w0_effort, "owner": "IT lead", "after": w0_after, "after_tier": "-"})
    return items


def wave_info(std, wid):
    for w in std["waves"]:
        if w["id"] == wid:
            return w
    raise KeyError(wid)


def action_text(std, ids):
    out = []
    for i in ids:
        out.append(std["interim"]["title"] if i == "RCD" else "%s %s" % (i, ex.action_by_id(std, i)["title"]))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("standard")
    ap.add_argument("inventory")
    ap.add_argument("--markdown")
    ap.add_argument("--csv")
    a = ap.parse_args()
    std = ex.load_standard(a.standard)
    rows = ex.load_inventory(a.inventory)
    items = build_plan(std, rows)
    order = [w["id"] for w in std["waves"]]
    items.sort(key=lambda i: (order.index(i["wave"]), -i["score"], i["site"]))

    print("WAVE     DUE      SITES  DAYS  NAME")
    print("-------  -------  -----  ----  ----------------------------------------")
    for w in std["waves"]:
        sub = [i for i in items if i["wave"] == w["id"]]
        if not sub:
            continue
        print("%-7s  day %-3d  %5d  %4.1f  %s" % (w["id"], w["dueDays"], len(sub), sum(i["effort"] for i in sub), w["name"]))
    print()
    print("WAVE     SITE                          TIER      SCORE  AFTER  DAYS  ACTIONS")
    print("-------  ----------------------------  --------  -----  -----  ----  -------------------")
    for i in items:
        if i["wave"] == "Monitor":
            continue
        print("%-7s  %-28s  %-8s  %5.1f  %5.1f  %4.1f  %s" % (i["wave"], i["site"][:28], i["tier"], i["score"], i["after"],
                                                           i["effort"], " ".join(i["actions"])))
    fixed = [i for i in items if i["wave"] in ("W1", "W2", "W3")]
    print()
    print("%d sites to fix, %.1f person days, plus %.1f for hiding. Score points %.1f before, %.1f after the fixes." % (
        len(fixed), sum(i["effort"] for i in fixed), sum(i["effort"] for i in items if i["wave"] == "W0"),
        sum(i["score"] for i in fixed), sum(i["after"] for i in fixed)))

    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["wave", "site_url", "site_name", "tier", "score", "owner", "effort_days", "actions", "score_after"])
            for i in items:
                w.writerow([i["wave"], i["url"], i["site"], i["tier"], i["score"], i["owner"], i["effort"], " ".join(i["actions"]), i["after"]])
    if a.markdown:
        with open(a.markdown, "w", encoding="utf-8") as fh:
            fh.write("# Copilot oversharing cleanup plan\n\n")
            fh.write("Planning figures from the standard. Dates count from the day the plan is approved.\n\n")
            for w in std["waves"]:
                sub = [i for i in items if i["wave"] == w["id"]]
                if not sub:
                    continue
                fh.write("## %s. %s (done by day %d)\n\n" % (w["id"], w["name"], w["dueDays"]))
                if w["id"] == "Monitor":
                    fh.write("%d sites. Review each one at the next quarterly check: %s.\n\n" % (len(sub), ", ".join(i["site"] for i in sub)))
                    continue
                fh.write("| Site | Tier | Owner | Days | What to do |\n|---|---|---|---|---|\n")
                for i in sub:
                    fh.write("| %s | %s | %s | %.1f | %s |\n" % (i["site"], i["tier"], i["owner"], i["effort"], "; ".join(action_text(std, i["actions"]))))
                fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
