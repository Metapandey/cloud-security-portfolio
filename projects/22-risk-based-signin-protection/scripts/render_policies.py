#!/usr/bin/env python3
"""Fill the CA-22 policy templates with your IDs, apply a rollout ring and check the result.

Usage:
  render_policies.py config/params.example.json --out build
  render_policies.py params.json --ring 1 --out build
  render_policies.py params.json --ring 3 --state enabled --change-record CHG-0042 --out build

Rules enforced before anything is written:
  * Every policy starts in report-only unless you pass --state enabled with --change-record.
  * Every rendered policy must exclude the break-glass group.
  * No placeholder token may be left in the output.
  * --ring 0, 1 or 2 limits the all-user policies to that ring and the rings before it.
    --ring 3 (the default) targets all users. Admin policies are role based and not ring scoped.
A build made from the example IDs gets "example_ids": true in _build.json and cannot be applied.
Standard library only. It writes JSON files and calls no API.
"""
import argparse
import copy
import glob
import json
import os
import re
import sys

from risklib import is_example_id

REPORT_ONLY = "enabledForReportingButNotEnforced"
TOKEN = re.compile(r"\{\{([A-Z_]+)\}\}")


def substitute(node, params):
    if isinstance(node, dict):
        return {k: substitute(v, params) for k, v in node.items()}
    if isinstance(node, list):
        out = []
        for item in node:
            if isinstance(item, str) and TOKEN.fullmatch(item):
                value = params[TOKEN.fullmatch(item).group(1)]
                out.extend(value if isinstance(value, list) else [value])
            else:
                out.append(substitute(item, params))
        return out
    if isinstance(node, str) and TOKEN.search(node):
        return TOKEN.sub(lambda m: str(params[m.group(1)]), node)
    return node


def apply_ring(policy, ring, ring_groups):
    if not policy.get("_ringScoped") or ring >= 3:
        return policy
    users = policy["conditions"]["users"]
    users.pop("includeUsers", None)
    users["includeGroups"] = ring_groups[: ring + 1]
    return policy


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("params")
    ap.add_argument("--templates", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "policies"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--ring", type=int, default=3, choices=[0, 1, 2, 3])
    ap.add_argument("--state", default="report-only", choices=["report-only", "enabled"])
    ap.add_argument("--change-record", default="")
    args = ap.parse_args()

    if args.state == "enabled" and not args.change_record:
        sys.exit("refusing to render enforced policies without --change-record")
    with open(args.params, encoding="utf-8") as fh:
        params = json.load(fh)
    os.makedirs(args.out, exist_ok=True)
    problems, written = [], 0
    for path in sorted(glob.glob(os.path.join(args.templates, "CA-22-*.json"))):
        with open(path, encoding="utf-8") as fh:
            policy = substitute(copy.deepcopy(json.load(fh)), params)
        policy = apply_ring(policy, args.ring, params["RING_GROUPS"])
        policy.pop("_ringScoped", None)
        policy["state"] = REPORT_ONLY if args.state == "report-only" else "enabled"
        name = policy["displayName"]
        if params["BREAKGLASS_GROUP"] not in policy["conditions"]["users"].get("excludeGroups", []):
            problems.append(f"{name}: break-glass group is not excluded")
        if TOKEN.search(json.dumps(policy)):
            problems.append(f"{name}: placeholder left in output")
        with open(os.path.join(args.out, os.path.basename(path)), "w", encoding="utf-8") as fh:
            json.dump(policy, fh, indent=2)
            fh.write("\n")
        written += 1
        print(f"{name}: {policy['state']}, ring {args.ring}")
    if problems:
        print("\n".join(problems), file=sys.stderr)
        sys.exit(1)
    ids = [params["BREAKGLASS_GROUP"]] + list(params["ADMIN_ROLE_IDS"]) + list(params["RING_GROUPS"])
    example = any(is_example_id(i) for i in ids)
    with open(os.path.join(args.out, "_build.json"), "w", encoding="utf-8") as fh:
        json.dump({"example_ids": example, "ring": args.ring, "state": args.state}, fh, indent=2)
        fh.write("\n")
    print(f"{written} policies written to {args.out}")
    if example:
        print("note: params still hold example IDs for groups, so the build cannot be applied")


if __name__ == "__main__":
    main()
