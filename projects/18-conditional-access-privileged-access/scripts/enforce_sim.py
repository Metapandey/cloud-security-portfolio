#!/usr/bin/env python3
"""Replay sign-in scenarios against a policy set, today and when report-only policies are enforced.

Usage: enforce_sim.py POLICIES LOCATIONS SCENARIOS
  POLICIES is a JSON file with a list of policies, or a folder of rendered policy files.
Exit code 1 when a scenario does not match what the design expects.

Expected values: ALLOW, LIMITED (browser session with restrictions) or BLOCK.
Break-glass and admin scenarios belong in the set. A passing run means no lockout in the model.
"""
import argparse

from calib import decide, load_json, load_policies, print_table


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("policies")
    ap.add_argument("locations")
    ap.add_argument("scenarios")
    args = ap.parse_args()
    policies, locations = load_policies(args.policies), load_json(args.locations)
    rows, bad = [], []
    for s in load_json(args.scenarios):
        now_o, now_d = decide(policies, s, locations, include_report_only=False)
        then_o, then_d = decide(policies, s, locations, include_report_only=True)
        ok = then_o == s["expect"]
        rows.append((s["name"], f"{now_o}: {now_d}", f"{then_o}: {then_d}",
                     "same" if (now_o, now_d) == (then_o, then_d) else "changes", s["expect"], "ok" if ok else "MISMATCH"))
        if not ok:
            bad.append(s["name"])
    print_table(rows, ["SCENARIO", "TODAY", "WHEN REPORT-ONLY IS ENFORCED", "CHANGE", "EXPECTED", "RESULT"])
    print(f"\n{len(rows)} scenarios, {len(bad)} mismatch(es)")
    for name in bad:
        print(f"  MISMATCH: {name}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
