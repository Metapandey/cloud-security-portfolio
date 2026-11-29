#!/usr/bin/env python3
"""Plan a file server move to Azure Files: blockers, sizes, tiers and copy time.

Usage: fileshare_check.py SHARES.csv TARGET.json
Exit code 1 when any blocker is found.
"""
import math
import sys

from modlib import load_csv, load_json, report, yes


def check(rows, target):
    findings = []
    for row in rows:
        name = row["share"]
        size = float(row["size_gb"])
        if int(row["longest_path"]) > target["max_path_length"]:
            findings.append(("BLOCKER", name, f"longest path {row['longest_path']} is over {target['max_path_length']}, shorten the tree first"))
        if yes(row["local_group_acls"]):
            findings.append(("BLOCKER", name, "ACLs use local server groups, replace them with domain or Entra groups before the copy"))
        if yes(row["alternate_streams"]):
            findings.append(("WARN", name, "Azure Files does not support alternate data streams, check what uses them"))
        quota = math.ceil(size * (1 + target["quota_headroom_pct"] / 100))
        tier = target["tier_by_pattern"].get(row["access_pattern"], "Hot")
        hours = size / target["throughput_gb_per_hour"]
        findings.append(("INFO", name, f"quota {quota} GiB, tier {tier}, about {hours:.1f} hours for the first copy"))
    return findings


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    rows, target = load_csv(argv[1]), load_json(argv[2])
    code = report(check(rows, target), f"File share plan ({len(rows)} shares)")
    total = sum(float(r["size_gb"]) for r in rows)
    print(f"Total {total:.0f} GB, about {total / target['throughput_gb_per_hour']:.1f} hours of copying in sequence")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
