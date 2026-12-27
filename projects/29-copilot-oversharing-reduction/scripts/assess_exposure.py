#!/usr/bin/env python3
"""Rank sites by how far Copilot can reach into oversharing, and say if the company is ready for wider licensing.

Usage, from the project folder:
    assess_exposure.py STANDARD INVENTORY.csv [--state now|interim|after] [--probes PROBES.json]
                       [--top N] [--csv FILE] [--markdown FILE] [--json FILE] [--fail-on Critical|High|Medium]

INVENTORY.csv has one row per site, OneDrive group or team, with the columns listed in exposure.py. The sample
in data/site-inventory.sample.csv is synthetic. On a real tenant, build the same columns from the SharePoint
Advanced Management data access governance reports, the sharing links report, Content Explorer counts, the
site list and query Q-01. Nothing in this script reads a tenant.

States:
    now      the inventory as given
    interim  Restricted Content Discovery on for the tiers in interim.tiers
    after    the permanent fixes applied to the tiers in fix.tiers

The gate at the end compares the result with the limits in the standard (no Critical or High sites, no Anyone
link on a site with sensitive items, and, when --probes is given, no probe leaks). It prints GO or HOLD with
the reasons. The exit code is 0 unless --fail-on is given and a site at that tier or above exists.
Standard library only.
"""
import argparse
import csv
import json
import sys

import exposure as ex
import probe_runner as pr


def build(std, rows, state):
    if state == "interim":
        rows = ex.interim_inventory(std, rows)
    elif state == "after":
        rows = ex.fixed_inventory(std, rows)
    out = []
    for r in rows:
        s = ex.score_site(std, r)
        ids = ex.applicable_actions(std, r)
        out.append({**r, **s, "actions": ids, "first_action": ids[0]})
    out.sort(key=lambda x: (-x["score"], x["site_name"]))
    return out


def gate(std, ranked, probe_leaks):
    g = std["gate"]
    reasons = []
    crit = sum(1 for r in ranked if r["tier"] == "Critical")
    high = sum(1 for r in ranked if r["tier"] == "High")
    anyone = sum(1 for r in ranked if r["anyone_links"] > 0 and r["sensitive_items"] > 0
                 and r["label"] not in std["exposure"]["openLabels"])
    if crit > g["maxCriticalSites"]:
        reasons.append("%d Critical sites, needs at most %d" % (crit, g["maxCriticalSites"]))
    if high > g["maxHighSites"]:
        reasons.append("%d High sites, needs at most %d" % (high, g["maxHighSites"]))
    if anyone > g["maxAnyoneLinksOnSensitiveSites"]:
        reasons.append("%d sites with Anyone links and sensitive items, needs at most %d" % (anyone, g["maxAnyoneLinksOnSensitiveSites"]))
    if probe_leaks is not None and probe_leaks > g["maxProbeLeaks"]:
        reasons.append("%d probe leaks, needs at most %d" % (probe_leaks, g["maxProbeLeaks"]))
    return ("HOLD" if reasons else "GO"), reasons


def short(url):
    return url.rsplit("/", 1)[1]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("standard")
    ap.add_argument("inventory")
    ap.add_argument("--state", choices=["now", "interim", "after"], default="now")
    ap.add_argument("--probes")
    ap.add_argument("--top", type=int, default=0)
    ap.add_argument("--csv")
    ap.add_argument("--markdown")
    ap.add_argument("--json")
    ap.add_argument("--fail-on", choices=["Critical", "High", "Medium"])
    a = ap.parse_args()
    std = ex.load_standard(a.standard)
    rows = ex.load_inventory(a.inventory)
    ranked = build(std, rows, a.state)
    shown = ranked[:a.top] if a.top else ranked

    print("%s, state: %s\n" % (std["tenant"], a.state))
    print("SCORE  TIER      WORKLOAD    SITE                          FIRST ACTION")
    print("-----  --------  ----------  ----------------------------  " + "-" * 56)
    for r in shown:
        title = ex.action_by_id(std, r["first_action"])["title"]
        print("%5.1f  %-8s  %-10s  %-28s  %s %s" % (r["score"], r["tier"], r["workload"], r["site_name"][:28], r["first_action"], title))
    print()
    counts = {t: sum(1 for r in ranked if r["tier"] == t) for t in ex.TIERS}
    print("TIER      SITES  SCORE POINTS")
    print("--------  -----  ------------")
    for t in ex.TIERS:
        print("%-8s  %5d  %12.1f" % (t, counts[t], sum(r["score"] for r in ranked if r["tier"] == t)))
    total = sum(r["score"] for r in ranked)
    print("\n%d sites, %.1f score points in total" % (len(ranked), total))

    leaks = None
    if a.probes:
        with open(a.probes, encoding="utf-8") as fh:
            probes = json.load(fh)
        res = pr.run(std, rows, probes)
        leaks = pr.leaks(res, a.state)
        print("%d probe leaks in this state (known gaps are shown as GAP in the after state and not counted)" % leaks)
    verdict, reasons = gate(std, ranked, leaks)
    print("\n%s: %s" % (std["gate"]["name"], verdict))
    for why in reasons:
        print("  - " + why)

    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["score", "tier", "workload", "site_url", "site_name", "owner", "first_action", "all_actions"])
            for r in ranked:
                w.writerow([r["score"], r["tier"], r["workload"], r["site_url"], r["site_name"], r["owner"],
                            r["first_action"], " ".join(r["actions"])])
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump([{k: r[k] for k in ("site_url", "site_name", "workload", "owner", "score", "tier", "actions")} for r in ranked], fh, indent=2)
            fh.write("\n")
    if a.markdown:
        with open(a.markdown, "w", encoding="utf-8") as fh:
            fh.write("# Oversharing assessment, state: %s\n\n| Score | Tier | Site | First action |\n|---|---|---|---|\n" % a.state)
            for r in ranked:
                fh.write("| %.1f | %s | %s | %s %s |\n" % (r["score"], r["tier"], r["site_name"], r["first_action"],
                                                          ex.action_by_id(std, r["first_action"])["title"]))
    if a.fail_on:
        order = ["Critical", "High", "Medium"]
        limit = order.index(a.fail_on)
        if any(r["tier"] in order[:limit + 1] for r in ranked):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
