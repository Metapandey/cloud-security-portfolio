#!/usr/bin/env python3
"""Error budget and burn rate report from hourly request counts.

Usage: slo_report.py slo/slos.yaml data/requests-hourly.csv

Prints, for each SLI: attainment over the window, error budget left, and the
burn rate over each alert window, with the alert that would fire. Uses the last
hour in the file as "now". Needs PyYAML. Exit code 1 if any page alert fires.
"""
import csv
import sys

try:
    import yaml
except ImportError:
    sys.exit("PyYAML is needed: pip install pyyaml")


def good_count(row, sli):
    total = row["total"]
    if sli == "availability":
        return total - row["errors_5xx"]
    if sli == "latency":
        return total - row["slow_over_400ms"]
    raise ValueError(f"unknown SLI {sli}")


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    cfg = yaml.safe_load(open(sys.argv[1], encoding="utf-8"))
    rows = []
    for r in csv.DictReader(open(sys.argv[2], encoding="utf-8")):
        rows.append({k: (v if k == "hour_utc" else int(v)) for k, v in r.items()})
    window = rows[-cfg["window_days"] * 24:]
    print(f"{cfg['service']}: {len(window)} hours ending {window[-1]['hour_utc']}")

    paged = False
    for sli in cfg["slis"]:
        name, objective = sli["name"], sli["objective"]
        budget = 1 - objective / 100
        total = sum(r["total"] for r in window)
        bad = total - sum(good_count(r, name) for r in window)
        attainment = 100 * (1 - bad / total)
        budget_left = 100 * (1 - (bad / total) / budget)
        print(f"\n{name}: objective {objective}%, attained {attainment:.3f}%, error budget left {budget_left:.1f}%")
        for al in cfg["alerts"]:
            hours = int(al["long_window_hours"])
            recent = window[-hours:]
            t = sum(r["total"] for r in recent)
            b = t - sum(good_count(r, name) for r in recent)
            burn = (b / t) / budget
            fires = burn >= al["burn_rate"]
            if fires and al["action"] == "page":
                paged = True
            state = f"FIRES -> {al['action']}" if fires else "ok"
            print(f"  {al['name']:<10} last {hours}h burn rate {burn:6.1f} (threshold {al['burn_rate']}): {state}")
    return 1 if paged else 0


if __name__ == "__main__":
    sys.exit(main())
