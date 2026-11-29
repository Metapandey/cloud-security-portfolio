#!/usr/bin/env python3
"""Group everything that still points at an old DC by the DC it points at.

Usage: dependency_report.py DEPENDENCIES.csv INVENTORY.csv
Each reference may be a DC name or an IP address, several separated by semicolons.
Exit code 1 when a dependency has no owner or points at nothing known.
"""
import sys

from dclib import load_csv


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    deps, inventory = load_csv(argv[1]), load_csv(argv[2])
    names = {dc["name"]: dc["name"] for dc in inventory}
    names.update({dc["ip"]: dc["name"] for dc in inventory})
    by_dc, problems = {}, []
    for dep in deps:
        refs = [r.strip() for r in dep["references"].split(";") if r.strip()]
        known = [names[r] for r in refs if r in names]
        if not known:
            problems.append(f"{dep['item']}: references {dep['references']}, which matches no DC in the inventory")
        if not dep["owner"].strip():
            problems.append(f"{dep['item']}: no owner, find one before the DC is demoted")
        for dc in sorted(set(known)):
            by_dc.setdefault(dc, []).append(dep)
    for dc in sorted(by_dc):
        print(f"{dc}: {len(by_dc[dc])} dependenc{'y' if len(by_dc[dc]) == 1 else 'ies'}")
        for dep in by_dc[dc]:
            print(f"  [{dep['type']}] {dep['item']} (owner: {dep['owner'] or 'NONE'})")
            print(f"      change: {dep['change_needed']}")
    print()
    print(f"{len(deps)} dependencies, {len(problems)} problem(s)")
    for problem in problems:
        print(f"PROBLEM {problem}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
