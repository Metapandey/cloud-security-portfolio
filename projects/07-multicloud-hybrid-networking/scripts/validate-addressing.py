#!/usr/bin/env python3
"""Check an address plan for overlapping ranges before any circuit is ordered.

Usage: python3 validate-addressing.py ../plan/addressing.json
Exit code 0 when there are no overlaps, 1 when there are, 2 on bad input.
"""
import ipaddress
import json
import sys


def load(path):
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    items = []
    for site in data.get("sites", []):
        for cidr in site["cidrs"]:
            items.append((site["name"], ipaddress.ip_network(cidr, strict=True)))
    for link in data.get("links", []):
        items.append((link["name"], ipaddress.ip_network(link["cidr"], strict=True)))
    return items


def find_overlaps(items):
    found = []
    for i, (name_a, net_a) in enumerate(items):
        for name_b, net_b in items[i + 1:]:
            if net_a.version == net_b.version and net_a.overlaps(net_b):
                found.append((name_a, str(net_a), name_b, str(net_b)))
    return found


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    try:
        items = load(argv[1])
    except (OSError, ValueError, KeyError) as err:
        print(f"Could not read plan: {err}")
        return 2
    overlaps = find_overlaps(items)
    if not overlaps:
        print(f"OK: {len(items)} ranges, no overlaps")
        return 0
    for name_a, cidr_a, name_b, cidr_b in overlaps:
        print(f"OVERLAP: {name_a} {cidr_a} and {name_b} {cidr_b}")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
