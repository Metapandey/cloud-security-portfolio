#!/usr/bin/env python3
"""Decide, per policy and ring, whether a risk policy is safe to enforce.

Usage: rollout_gate.py STANDARD.json REPORT_ONLY_RESULTS.json
Exit code 1 when any policy has a STOP or HOLD ring.

REPORT_ONLY_RESULTS.json has two lists, the shape queries/report-only-by-ring.kql returns:
  daily    one row per day, policy and ring: sign-ins evaluated and how many would be prompted
  blocked  one row per user who would fail or be blocked, with whether they had a business need

Rules (standard gate): at least min_days of data, at least min_evaluated sign-ins in total,
prompt rate at or below max_prompt_rate_pct, no more than max_blocked_business_users users
blocked who had a business need. A break-glass account in the blocked list is always STOP.
A ring is GO only if every ring before it for the same policy is GO.
"""
import argparse
import sys
from collections import defaultdict

from risklib import load_json, parse_day, print_table


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("standard")
    ap.add_argument("results")
    args = ap.parse_args()
    std, data = load_json(args.standard), load_json(args.results)
    gate = std["gate"]
    days, evaluated, prompted = defaultdict(set), defaultdict(int), defaultdict(int)
    for r in data["daily"]:
        key = (r["policy"], r["ring"])
        days[key].add(r["date"])
        evaluated[key] += r["evaluated"]
        prompted[key] += r["prompted"]
    blocked_rows = defaultdict(list)
    for b in data["blocked"]:
        blocked_rows[(b["policy"], b["ring"])].append(b)

    rows, bad = [], False
    for pol in sorted({k[0] for k in days}):
        chain_ok = True
        for ring in sorted(k[1] for k in days if k[0] == pol):
            key = (pol, ring)
            span = (max(parse_day(d) for d in days[key]) - min(parse_day(d) for d in days[key])).days + 1
            rate = 100.0 * prompted[key] / evaluated[key] if evaluated[key] else 0.0
            hits = blocked_rows[key]
            business = sorted({b["upn"] for b in hits if b["business_need"] and b["userType"] != "breakglass"})
            reasons = []
            if any(b["userType"] == "breakglass" for b in hits):
                verdict = "STOP"
                reasons.append("break-glass account would be affected, fix the exclusion")
            else:
                verdict = "GO"
                if span < gate["min_days"]:
                    reasons.append(f"only {span} days of data, need {gate['min_days']}")
                if evaluated[key] < gate["min_evaluated"]:
                    reasons.append(f"only {evaluated[key]} sign-ins, need {gate['min_evaluated']}")
                if rate > gate["max_prompt_rate_pct"]:
                    reasons.append(f"prompt rate {rate:.1f}% is above {gate['max_prompt_rate_pct']}%")
                if len(business) > gate["max_blocked_business_users"]:
                    reasons.append(f"{len(business)} user(s) with a business need would be blocked: {', '.join(u.split('@')[0] for u in business)}")
                if reasons:
                    verdict = "HOLD"
                elif not chain_ok:
                    verdict = "HOLD"
                    reasons.append("an earlier ring is not GO")
            if verdict != "GO":
                chain_ok = False
                bad = True
            short_pol = pol.split(" ")[0]
            rows.append([short_pol, ring, verdict, span, evaluated[key], f"{rate:.1f}%", len({b["upn"] for b in hits}), "; ".join(reasons) or "ready to enforce"])
    print_table(["POLICY", "RING", "VERDICT", "DAYS", "SIGN-INS", "PROMPT", "WOULD FAIL", "NOTE"], rows)
    print()
    go = sum(1 for r in rows if r[2] == "GO")
    print(f"{go} of {len(rows)} policy and ring pairs are GO")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
