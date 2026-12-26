#!/usr/bin/env python3
"""Decide, per policy and ring, whether it is safe to enforce.

Usage: rollout_gate.py RESULTS.json BASELINE.json
Exit code 1 when any policy has a STOP or HOLD ring.

RESULTS.json has two lists, the shape two queries return:
  daily     queries/report-only-daily-by-ring.kql: one row per day, policy and ring with the number of sign-ins evaluated
  failures  queries/report-only-failures-by-ring.kql: one row per sign-in that would fail. Remove rows with no business need first

Rules (from baseline gate): at least min_days of data, at least min_applied sign-ins,
failure rate at or below max_failure_rate_pct. A break-glass failure is always STOP.
A ring is GO only if every ring before it is GO as well.
"""
import argparse
from collections import defaultdict
from datetime import date

from calib import load_json, parse_day, print_table


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("results")
    ap.add_argument("baseline")
    args = ap.parse_args()
    data, gate = load_json(args.results), load_json(args.baseline)["gate"]
    ring_names = {r["ring"]: r["name"] for r in load_json(args.baseline)["rings"]}
    days, evaluated = defaultdict(set), defaultdict(int)
    for r in data["daily"]:
        key = (r["policy"], r["ring"])
        days[key].add(r["date"])
        evaluated[key] += r["evaluated"]
    fail_rows = defaultdict(list)
    for f in data["failures"]:
        fail_rows[(f["policy"], f["ring"])].append(f)

    policies = sorted({k[0] for k in days})
    rows, notes, blocked_policies = [], [], 0
    for pol in policies:
        chain_ok = True
        rings = sorted(k[1] for k in days if k[0] == pol)
        for ring in rings:
            key = (pol, ring)
            span = (max(parse_day(d) for d in days[key]) - min(parse_day(d) for d in days[key])).days + 1
            fails = fail_rows[key]
            users = sorted({f["upn"] for f in fails})
            rate = 100.0 * len(fails) / evaluated[key] if evaluated[key] else 0.0
            reasons = []
            if any(f["userType"] == "breakglass" for f in fails):
                verdict = "STOP"
                reasons.append("break-glass account would fail")
            else:
                verdict = "GO"
                if span < gate["min_days"]:
                    reasons.append(f"only {span} days of data, need {gate['min_days']}")
                if evaluated[key] < gate["min_applied"]:
                    reasons.append(f"only {evaluated[key]} sign-ins, need {gate['min_applied']}")
                if rate > gate["max_failure_rate_pct"]:
                    reasons.append(f"failure rate {rate:.1f}% is above {gate['max_failure_rate_pct']}%")
                if reasons:
                    verdict = "HOLD"
            if verdict == "GO" and not chain_ok:
                verdict = "WAIT"
                reasons.append("an earlier ring is not GO")
            if verdict != "GO":
                chain_ok = False
            rows.append((pol.split(" ")[0], f"{ring} {ring_names.get(ring, '')}".strip(), span, evaluated[key],
                         len(fails), f"{rate:.1f}%", len(users), verdict))
            if verdict in ("STOP", "HOLD"):
                blocked_policies += 1
                why = "; ".join(reasons)
                notes.append(f"{pol.split(' ')[0]} ring {ring}: {why}")
                for reason in sorted({f['reason'] for f in fails}):
                    names = ", ".join(sorted({f["upn"] for f in fails if f["reason"] == reason})[:3])
                    notes.append(f"    cause: {reason} ({names})")
    print_table(rows, ["POLICY", "RING", "DAYS", "EVALUATED", "FAILURES", "RATE", "USERS", "VERDICT"])
    print()
    print("\n".join(notes))
    print(f"\n{len(rows)} policy and ring pairs, {blocked_policies} STOP or HOLD")
    return 1 if blocked_policies else 0


if __name__ == "__main__":
    raise SystemExit(main())
