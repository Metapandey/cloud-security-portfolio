#!/usr/bin/env python3
"""Showback, budget forecast and cost anomaly report from a daily cost export.

Usage:
  pip install pyyaml
  python3 scripts/cost_report.py data/cost-daily.sample.csv config/budgets.yaml [--today 2026-11-27]

Input columns: date, customer, environment, cost_centre, meter_category, cost.
The forecast is a simple run rate: month to date divided by days elapsed, times days in the
month. When the data ends on the last day of a month, that closed month is reported. An anomaly is a day where one customer, environment and meter category costs more than
the mean plus N standard deviations of the previous days, and at least min_increase above the
mean. Days already flagged are left out of later baselines so a multi-day incident keeps firing.
Exit code 1 when a forecast is over budget or an anomaly is found.
"""
import calendar
import csv
import statistics
import sys
from collections import defaultdict
from datetime import date, timedelta

import yaml


def month_key(d):
    return d.year * 12 + d.month


def main(argv):
    today = None
    if "--today" in argv:
        i = argv.index("--today")
        today = date.fromisoformat(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    if len(argv) != 3:
        print(__doc__)
        return 2

    rows = []
    for r in csv.DictReader(open(argv[1], encoding="utf-8")):
        rows.append((date.fromisoformat(r["date"]), r["customer"], r["environment"],
                     r["cost_centre"], r["meter_category"], float(r["cost"])))
    cfg = yaml.safe_load(open(argv[2], encoding="utf-8"))
    last = max(r[0] for r in rows)
    today = today or last + timedelta(days=1)
    if not any(month_key(r[0]) == month_key(today) for r in rows):
        # On the first day of a month there is no cost data for it yet, so report the month that just closed.
        today = last
    cur = month_key(today)
    prev = cur - 1
    days_in_month = calendar.monthrange(today.year, today.month)[1]
    elapsed = len({r[0] for r in rows if month_key(r[0]) == cur})
    cur_name = today.strftime("%b")
    prev_d = date(today.year - (1 if today.month == 1 else 0), 12 if today.month == 1 else today.month - 1, 1)
    prev_name = prev_d.strftime("%b")
    prev_days = calendar.monthrange(prev_d.year, prev_d.month)[1]
    cur_mtd = defaultdict(float)
    prev_tot = defaultdict(float)
    for d, cust, env, cc, cat, cost in rows:
        if month_key(d) == cur:
            cur_mtd[cust] += cost
        elif month_key(d) == prev:
            prev_tot[cust] += cost

    fail = False
    cur_label = f"{cur_name} to date"
    print(f"cost data to {last.isoformat()}, {elapsed} of {days_in_month} days of {today.strftime('%B')} elapsed, currency {cfg['currency']}")
    print()
    print("budget forecast by customer")
    print(f"  {'customer':<22}{prev_name:>10}{cur_label:>14}{'forecast':>10}{'budget':>9}{'used':>7}  status")
    for cust, budget in cfg["customers"].items():
        forecast = cur_mtd[cust] / elapsed * days_in_month
        pct = 100 * forecast / budget
        if forecast > budget:
            status, fail = "OVER", True
        elif pct >= cfg["warn_at_forecast_pct"]:
            status = "WARN"
        else:
            status = "ok"
        print(f"  {cust:<22}{prev_tot[cust]:>10,.0f}{cur_mtd[cust]:>14,.0f}{forecast:>10,.0f}{budget:>9,}{pct:>6.0f}%  {status}")

    cat_cur, cat_prev = defaultdict(float), defaultdict(float)
    for d, cust, env, cc, cat, cost in rows:
        if month_key(d) == cur:
            cat_cur[cat] += cost / elapsed
        elif month_key(d) == prev:
            cat_prev[cat] += cost / prev_days
    movers = sorted(((cat_cur[c] - cat_prev[c]) * 30, c) for c in cat_cur)
    print()
    print(f"largest increases, daily average {cur_name} against {prev_name}, as a 30 day amount")
    for delta, cat in movers[::-1][:3]:
        print(f"  {cat:<20}{delta:>+10,.0f}")

    total = sum(cur_mtd.values())
    untagged = sum(r[5] for r in rows if month_key(r[0]) == cur and r[3] == "untagged")
    print()
    print(f"cost with no cost centre tag: {untagged:,.0f} of {total:,.0f} ({100 * untagged / total:.1f}%) in {cur_name} to date")

    series = defaultdict(lambda: defaultdict(float))
    for d, cust, env, cc, cat, cost in rows:
        series[(cust, env, cat)][d] += cost
    an = cfg["anomaly"]
    found = []
    for key, daily in sorted(series.items()):
        flagged = set()
        for k in range(an["check_last_days"], 0, -1):
            day = last - timedelta(days=k - 1)
            base = [daily[day - timedelta(days=j)] for j in range(1, an["baseline_days"] + 1)
                    if (day - timedelta(days=j)) in daily and (day - timedelta(days=j)) not in flagged]
            if len(base) < 7:
                continue
            mean, sd = statistics.mean(base), statistics.pstdev(base)
            if daily[day] > mean + an["sigma"] * sd and daily[day] - mean >= an["min_increase"]:
                flagged.add(day)
                found.append((key, day, daily[day], mean))
    print()
    if found:
        fail = True
        print(f"anomalies in the last {an['check_last_days']} days")
        for (cust, env, cat), day, v, mean in found:
            print(f"  {day.isoformat()}  {cust} {env} {cat}: {v:,.0f} against a normal {mean:,.0f}")
    else:
        print("no anomalies in the last days")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
