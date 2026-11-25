#!/usr/bin/env python3
"""Check a retention tier file for internal contradictions.

Usage: validate-retention.py config/retention-tiers.json
Exit code 0 when clean, 1 when any problem is found.
"""
import json
import sys


def check(tiers):
    problems = []
    names = [t["name"] for t in tiers]
    if len(names) != len(set(names)):
        problems.append("tier names are not unique")
    for t in tiers:
        n = t["name"]
        if t["backupFrequencyHours"] > t["rpoHours"]:
            problems.append(f"{n}: backups every {t['backupFrequencyHours']}h cannot meet an RPO of {t['rpoHours']}h")
        if t["weeklyWeeks"] * 7 < t["dailyDays"]:
            problems.append(f"{n}: weekly points kept for less time than daily points")
        if t["monthlyMonths"] and t["monthlyMonths"] * 30 < t["weeklyWeeks"] * 7:
            problems.append(f"{n}: monthly points kept for less time than weekly points")
        if t["rtoHours"] < 1:
            problems.append(f"{n}: RTO under one hour needs replication, not restore from backup")
        if t["drReplication"] and t["rtoHours"] > 24:
            problems.append(f"{n}: replication is on but the RTO is over 24h, check the tier is not over built")
    return problems


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    with open(sys.argv[1], encoding="utf-8") as f:
        tiers = json.load(f)["tiers"]
    problems = check(tiers)
    for p in problems:
        print("PROBLEM:", p)
    if not problems:
        print(f"OK: {len(tiers)} tiers checked, no problems found")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
