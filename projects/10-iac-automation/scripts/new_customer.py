#!/usr/bin/env python3
"""Turn the customer list into Terraform variable files and a pipeline matrix.

Usage: new_customer.py data/customers.csv terraform/customers pipelines/customers.json [--check]

For each row it writes <code>-<env>.tfvars with a standard subnet layout carved
from the customer's address space, then writes one pipeline matrix file. With
--check it only validates and writes nothing. Exit code 1 on any problem.

Checks: code format, environment name, duplicate code and environment pairs,
address space size, and overlapping address spaces across all customers.
"""
import csv
import ipaddress
import json
import os
import re
import sys

ENVIRONMENTS = {"dev", "test", "prod"}
# Standard layout: every customer gets the same four subnets, carved in order from a /22.
SUBNET_LAYOUT = [("snet-app", 24), ("snet-data", 24), ("snet-pe", 25), ("snet-mgmt", 26)]


def carve(space):
    net = ipaddress.ip_network(space)
    cursor = int(net.network_address)
    result = {}
    for name, prefix in SUBNET_LAYOUT:
        size = 2 ** (32 - prefix)
        cursor = (cursor + size - 1) // size * size  # align to the subnet size
        sub = ipaddress.ip_network(f"{ipaddress.ip_address(cursor)}/{prefix}")
        if not sub.subnet_of(net):
            raise ValueError(f"{space} is too small for the standard subnet layout")
        result[name] = str(sub)
        cursor += size
    return result


def validate(rows):
    problems, seen, nets = [], set(), []
    for i, r in enumerate(rows, start=2):
        if not all(r.get(k) for k in ("customer_code","environment","address_space","owner","cost_centre","subscription_id")):
            problems.append(f"line {i}: incomplete customer")
            continue
        if not re.fullmatch(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", r["subscription_id"]):
            problems.append(f"line {i}: invalid subscription ID")
        if any(not re.fullmatch(r"[a-zA-Z0-9_.@+ -]{1,128}",r[k]) for k in ("owner","cost_centre")):
            problems.append(f"line {i}: use plain text for the owner and cost centre")
        key = (r["customer_code"], r["environment"])
        if not re.fullmatch(r"[a-z]{3,8}", r["customer_code"]):
            problems.append(f"line {i}: customer_code '{r['customer_code']}' must be 3 to 8 lowercase letters")
        if r["environment"] not in ENVIRONMENTS:
            problems.append(f"line {i}: environment '{r['environment']}' must be dev, test or prod")
        if key in seen:
            problems.append(f"line {i}: {key[0]} {key[1]} appears twice")
        seen.add(key)
        try:
            net = ipaddress.ip_network(r["address_space"])
            if net.version != 4:
                problems.append(f"line {i}: need an IPv4 range")
                continue
            if net.prefixlen > 22:
                problems.append(f"line {i}: {net} is smaller than a /22")
            for other_key, other in nets:
                if net.overlaps(other):
                    problems.append(f"line {i}: {net} overlaps {other} ({other_key[0]} {other_key[1]})")
            nets.append((key, net))
        except ValueError as e:
            problems.append(f"line {i}: {e}")
    return problems


def tfvars(r, subnets):
    lines = [
        f'subscription_id = "{r["subscription_id"]}"',
        f'customer_code   = "{r["customer_code"]}"',
        f'environment     = "{r["environment"]}"',
        f'address_space   = ["{r["address_space"]}"]',
        f'owner           = "{r["owner"]}"',
        f'cost_centre     = "{r["cost_centre"]}"',
        "",
        "subnets = {",
    ]
    lines += [f'  "{k}"{(9-len(k))*" "} = "{v}"' for k, v in subnets.items()]
    lines += ["}", ""]
    return "\n".join(lines)


def main():
    args = [a for a in sys.argv[1:] if a != "--check"]
    check_only = "--check" in sys.argv
    if len(args) != 3:
        print(__doc__)
        return 2
    rows = list(csv.DictReader(open(args[0], encoding="utf-8")))
    problems = validate(rows)
    if problems:
        for p in problems:
            print("PROBLEM:", p)
        return 1
    matrix = {}
    for r in rows:
        name = f"{r['customer_code']}-{r['environment']}"
        subnets = carve(r["address_space"])
        if not check_only:
            with open(os.path.join(args[1], f"{name}.tfvars"), "w", encoding="utf-8") as f:
                f.write(tfvars(r, subnets))
        matrix[name.replace("-", "_")] = {"customer": name, "environment": r["environment"]}
        print(f"{name}: {', '.join(f'{k} {v}' for k, v in subnets.items())}")
    if not check_only:
        with open(args[2], "w", encoding="utf-8") as f:
            json.dump(matrix, f, indent=2)
            f.write("\n")
    print(f"{len(rows)} customer environments {'checked' if check_only else 'written'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
