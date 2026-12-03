#!/usr/bin/env python3
"""Decide whether each report-only Conditional Access policy is ready to enforce.

Usage:
  report_only_review.py SIGNINS.json BASELINE.json

SIGNINS.json is a list of sign-ins that carry conditionalAccessPolicies results, exported from
the SigninLogs table or from Microsoft Graph (auditLogs/signIns). See
queries/report-only-results.kql and scripts/collect-entra-exports.sh.

For each policy it counts the sign-ins the policy applied to and how many would have failed,
groups the failures by cause, and gives a verdict:

  READY      enough sign-ins, failure rate within the baseline, nobody who must never fail
  NOT READY  too few sign-ins, failure rate above the limit, or an admin or break-glass
             account would have failed

reportOnlyInterrupted (the user would be asked for MFA) is counted as a prompt, not a failure.
Exit code 0 when every policy is READY, 1 otherwise, 2 on bad usage.
"""
import argparse
import sys
from collections import Counter, defaultdict

from ztlib import load_json, print_table


def cause(rec):
    """Short reason a sign-in would fail, from what the record shows."""
    if rec["clientAppUsed"] in ("other", "exchangeActiveSync"):
        return "legacy client"
    if not rec["deviceCompliant"]:
        return "device not compliant"
    if rec["authMethod"] not in ("fido2", "windowsHello"):
        return "no phishing-resistant method"
    return "other"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("signins")
    ap.add_argument("baseline")
    args = ap.parse_args()
    signins = load_json(args.signins)
    cfg = load_json(args.baseline)["reportOnly"]

    stats = defaultdict(lambda: Counter())
    fail_users = defaultdict(set)
    causes = defaultdict(Counter)
    critical_fail = defaultdict(set)
    for rec in signins:
        for pol in rec.get("conditionalAccessPolicies", []):
            result = pol["result"]
            if not result.startswith("reportOnly") or result == "reportOnlyNotApplied":
                continue
            name = pol["displayName"]
            stats[name]["applied"] += 1
            if result == "reportOnlySuccess":
                stats[name]["success"] += 1
            elif result == "reportOnlyInterrupted":
                stats[name]["prompt"] += 1
            elif result == "reportOnlyFailure":
                stats[name]["failure"] += 1
                fail_users[name].add(rec["userPrincipalName"])
                causes[name][cause(rec)] += 1
                if rec["accountType"] in cfg["neverFailAccountTypes"]:
                    critical_fail[name].add(rec["userPrincipalName"])

    rows, verdicts, notes = [], {}, []
    for name in sorted(stats):
        s = stats[name]
        rate = 100.0 * s["failure"] / s["applied"]
        reasons = []
        if s["applied"] < cfg["minSignIns"]:
            reasons.append(f"only {s['applied']} sign-ins, need {cfg['minSignIns']}")
        if rate > cfg["maxFailureRatePercent"]:
            reasons.append(f"failure rate {rate:.1f}% is above {cfg['maxFailureRatePercent']}%")
        if critical_fail[name]:
            reasons.append("would fail for " + ", ".join(sorted(critical_fail[name])))
        verdicts[name] = "NOT READY" if reasons else "READY"
        rows.append((name, s["applied"], s["success"], s["prompt"], s["failure"], f"{rate:.1f}%",
                     len(fail_users[name]), verdicts[name]))
        for reason in reasons:
            notes.append(f"  {name}: {reason}")
        for why, count in causes[name].most_common():
            notes.append(f"  {name}: {count} failure(s), {why}")

    print_table(rows, ["POLICY", "APPLIED", "OK", "PROMPT", "FAIL", "RATE", "USERS", "VERDICT"])
    print()
    print("\n".join(notes))
    not_ready = [n for n, v in verdicts.items() if v != "READY"]
    print(f"\n{len(verdicts)} policies reviewed, {len(not_ready)} not ready")
    return 1 if not_ready else 0


if __name__ == "__main__":
    sys.exit(main())
