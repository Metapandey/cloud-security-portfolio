#!/usr/bin/env python3
"""Turn an inventory and a dependency list into migration waves.

Rules:
  1. An application never moves before the applications it depends on, unless
     they sit in the same wave.
  2. Applications that depend on each other in a loop are moved together.
  3. A small pilot wave of low-criticality applications goes first.
  4. Within the same dependency level, less critical applications go first.
  5. A wave holds at most --max-servers servers.

Standard library only. Usage:
  python3 wave_planner.py --inventory ../templates/inventory.csv \
      --dependencies ../templates/dependencies.csv --out wave-plan.csv
"""
import argparse
import csv
import sys
from collections import defaultdict


def load(inventory_path, dependency_path):
    apps = defaultdict(lambda: {"servers": 0, "tier": 3, "sources": set()})
    with open(inventory_path, newline="") as f:
        for row in csv.DictReader(f):
            a = apps[row["app"]]
            a["servers"] += 1
            a["tier"] = min(a["tier"], int(row["tier"]))  # lower number = more critical
            a["sources"].add(row["source"])
    deps = defaultdict(set)
    with open(dependency_path, newline="") as f:
        for row in csv.DictReader(f):
            if row["app"] not in apps or row["depends_on"] not in apps:
                sys.exit(f"Dependency refers to an unknown app: {row['app']} -> {row['depends_on']}")
            deps[row["app"]].add(row["depends_on"])
    return apps, deps


def components(apps, deps):
    """Strongly connected components (Kosaraju). Returns {app: component id}."""
    order, seen = [], set()

    def visit(n):
        stack = [(n, iter(sorted(deps.get(n, ()))))]
        seen.add(n)
        while stack:
            node, it = stack[-1]
            for nxt in it:
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append((nxt, iter(sorted(deps.get(nxt, ())))))
                    break
            else:
                order.append(node)
                stack.pop()

    for n in sorted(apps):
        if n not in seen:
            visit(n)

    reverse = defaultdict(set)
    for a, ds in deps.items():
        for d in ds:
            reverse[d].add(a)

    comp, cid = {}, 0
    for n in reversed(order):
        if n in comp:
            continue
        stack = [n]
        comp[n] = cid
        while stack:
            cur = stack.pop()
            for nxt in reverse.get(cur, ()):
                if nxt not in comp:
                    comp[nxt] = cid
                    stack.append(nxt)
        cid += 1
    return comp


def plan(apps, deps, max_servers, pilot_apps):
    comp = components(apps, deps)
    groups = defaultdict(list)
    for a, c in comp.items():
        groups[c].append(a)

    # dependency edges between groups
    gdeps = defaultdict(set)
    for a, ds in deps.items():
        for d in ds:
            if comp[a] != comp[d]:
                gdeps[comp[a]].add(comp[d])

    level = {}

    def lvl(g):
        if g not in level:
            level[g] = 1 + max((lvl(d) for d in gdeps.get(g, ())), default=-1)
        return level[g]

    for g in groups:
        lvl(g)

    def size(g):
        return sum(apps[a]["servers"] for a in groups[g])

    def tier(g):
        return min(apps[a]["tier"] for a in groups[g])

    ordered = sorted(groups, key=lambda g: (level[g], -tier(g), sorted(groups[g])[0]))

    # pilot: lowest level, least critical groups, no more than pilot_apps applications
    pilot, rest = [], []
    for g in ordered:
        if level[g] == 0 and tier(g) == 3 and sum(len(groups[x]) for x in pilot) + len(groups[g]) <= pilot_apps:
            pilot.append(g)
        else:
            rest.append(g)

    waves = []
    if pilot:
        waves.append(pilot)
    current, count = [], 0
    for g in rest:
        if current and count + size(g) > max_servers:
            waves.append(current)
            current, count = [], 0
        current.append(g)
        count += size(g)
    if current:
        waves.append(current)

    # A wave is only valid if every dependency is in the same or an earlier wave.
    wave_of = {g: i for i, w in enumerate(waves) for g in w}
    for g, ds in gdeps.items():
        for d in ds:
            if wave_of[d] > wave_of[g]:
                sys.exit("Internal error: dependency ordering was broken by wave packing")
    return waves, groups, level, size, tier


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--inventory", required=True)
    p.add_argument("--dependencies", required=True)
    p.add_argument("--max-servers", type=int, default=8)
    p.add_argument("--pilot-apps", type=int, default=2)
    p.add_argument("--out", default="wave-plan.csv")
    args = p.parse_args()

    apps, deps = load(args.inventory, args.dependencies)
    waves, groups, level, size, tier = plan(apps, deps, args.max_servers, args.pilot_apps)

    with open(args.out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["wave", "app", "servers", "tier", "sources", "depends_on", "moved_with"])
        for i, wave in enumerate(waves):
            for g in wave:
                for a in sorted(groups[g]):
                    others = sorted(set(groups[g]) - {a})
                    w.writerow([
                        f"W{i}", a, apps[a]["servers"], apps[a]["tier"],
                        "+".join(sorted(apps[a]["sources"])),
                        "+".join(sorted(deps.get(a, ()))),
                        "+".join(others),
                    ])
    for i, wave in enumerate(waves):
        names = [a for g in wave for a in sorted(groups[g])]
        print(f"W{i}: {sum(size(g) for g in wave)} servers  {', '.join(names)}")


if __name__ == "__main__":
    main()
