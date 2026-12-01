#!/usr/bin/env python3
"""Rank Security Command Center findings and flag the ones past their fix time.

Usage:
  scc_triage.py FINDINGS.json EXCEPTIONS.json BASELINE.json [--today YYYY-MM-DD]

FINDINGS.json is a flat list with id, category, severity, state, findingClass, mute,
resourceName and createTime. The runbook shows how to flatten gcloud output to this shape.

Rules
  Only ACTIVE and UNMUTED findings are triaged.
  Score = severity weight + class weight + exposure bonus (internet facing category)
          + SLA breach bonus (open longer than the days allowed for its severity).
  A finding with a live exception is listed apart and does not count as a breach.
  An exception past its expiry date is reported and the finding is triaged as normal.

Exit code 0 when nothing is past its SLA and no exception has expired, 1 otherwise.
"""
import argparse
import sys

from gcplib import load_json, parse_day, print_table, today_or


def matching_exception(finding, exceptions):
    for exc in exceptions:
        if exc["category"] == finding["category"] and exc["resourceContains"] in finding["resourceName"]:
            return exc
    return None


def triage(findings, exceptions, cfg, today):
    ranked, excepted, expired = [], [], []
    ignored = 0
    for f in findings:
        if f["state"] != "ACTIVE" or f.get("mute") == "MUTED":
            ignored += 1
            continue
        age = (today - parse_day(f["createTime"])).days
        sla = cfg["slaDays"][f["severity"]]
        exc = matching_exception(f, exceptions)
        if exc and parse_day(exc["expires"]) >= today:
            excepted.append((f, exc))
            continue
        if exc:
            expired.append((f, exc))
        breach = age > sla
        exposed = f["category"] in cfg["internetExposedCategories"]
        score = cfg["severityWeight"][f["severity"]] + cfg["classWeight"].get(f["findingClass"], 0)
        score += cfg["exposureBonus"] if exposed else 0
        score += cfg["slaBreachBonus"] if breach else 0
        ranked.append({"finding": f, "age": age, "sla": sla, "breach": breach, "exposed": exposed, "score": score})
    ranked.sort(key=lambda r: (-r["score"], r["finding"]["id"]))
    return ranked, excepted, expired, ignored


def short_resource(name):
    return name.rsplit("/", 1)[-1]


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("findings")
    parser.add_argument("exceptions")
    parser.add_argument("baseline")
    parser.add_argument("--today", help="fix the clock, format YYYY-MM-DD")
    args = parser.parse_args(argv)

    cfg = load_json(args.baseline)["scc"]
    today = today_or(args.today)
    ranked, excepted, expired, ignored = triage(load_json(args.findings), load_json(args.exceptions), cfg, today)

    rows = []
    for r in ranked:
        f = r["finding"]
        flags = ("EXPOSED " if r["exposed"] else "") + ("SLA " if r["breach"] else "")
        rows.append((r["score"], f["severity"], f["category"], short_resource(f["resourceName"]), f"{r['age']}d of {r['sla']}d", flags.strip() or "-"))
    print_table(rows, ["SCORE", "SEVERITY", "CATEGORY", "RESOURCE", "AGE", "FLAGS"])

    breaches = sum(1 for r in ranked if r["breach"])
    print(f"\n{len(ranked)} findings to work, {breaches} past SLA, {len(excepted)} under a live exception, {ignored} inactive or muted")
    for f, exc in excepted:
        print(f"  EXCEPTION  {f['category']} on {short_resource(f['resourceName'])}: owner {exc['owner']}, expires {exc['expires']}")
    for f, exc in expired:
        print(f"  EXPIRED    {f['category']} on {short_resource(f['resourceName'])}: exception ended {exc['expires']}, owner {exc['owner']}")
    return 1 if breaches or expired else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
