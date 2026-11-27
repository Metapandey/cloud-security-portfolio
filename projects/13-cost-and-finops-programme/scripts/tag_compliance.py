#!/usr/bin/env python3
"""Check a resource inventory against the tagging standard and price the gaps.

Usage:
  python3 scripts/tag_compliance.py data/resources.sample.csv config/tagging-standard.json

The CSV needs the columns resource, type, customer, monthly_cost and one tag_<name>
column for every required tag. Exit code 1 when compliance is below the minimum in the
standard, so it can run as a pipeline gate.
"""
import csv
import json
import re
import sys
from collections import Counter


def check(row, std):
    problems = []
    for tag in std["required_tags"]:
        value = (row.get(f"tag_{tag}") or "").strip()
        if not value:
            problems.append(f"missing {tag}")
            continue
        allowed = std.get("allowed_values", {}).get(tag)
        if allowed and value not in allowed:
            problems.append(f"invalid {tag} '{value}'")
        pattern = std.get("patterns", {}).get(tag)
        if pattern and not re.fullmatch(pattern, value):
            problems.append(f"invalid {tag} '{value}'")
    return problems


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    rows = list(csv.DictReader(open(argv[1], encoding="utf-8")))
    std = json.load(open(argv[2], encoding="utf-8"))

    total_cost = sum(float(r["monthly_cost"]) for r in rows)
    bad = []
    kinds = Counter()
    for r in rows:
        p = check(r, std)
        if p:
            bad.append((r, p))
            for item in p:
                kinds[item.split(" '")[0]] += 1

    ok = len(rows) - len(bad)
    pct = 100 * ok / len(rows)
    bad_cost = sum(float(r["monthly_cost"]) for r, _ in bad)

    print(f"{len(rows)} resources checked against {len(std['required_tags'])} required tags")
    print(f"compliant: {ok} ({pct:.1f}%), minimum {std['min_compliance_pct']}%")
    print(f"monthly cost of non-compliant resources: {bad_cost:,.2f} of {total_cost:,.2f} ({100 * bad_cost / total_cost:.1f}%)")
    print()
    print("problems by kind:")
    for kind, n in kinds.most_common():
        print(f"  {kind:<24} {n}")
    print()
    print("non-compliant resources, most expensive first:")
    for r, p in sorted(bad, key=lambda x: -float(x[0]["monthly_cost"])):
        print(f"  {r['resource']:<20} {r['customer']:<20} {float(r['monthly_cost']):>9.2f}  {'; '.join(p)}")

    return 0 if pct >= std["min_compliance_pct"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
