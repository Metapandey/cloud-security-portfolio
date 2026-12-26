#!/usr/bin/env python3
"""Fill the policy templates with your IDs, apply a rollout ring and check the result.

Usage:
  render_policies.py config/params.example.json --out build
  render_policies.py config/params.example.json --ring 1 --policy CA-18-01 --out build
  render_policies.py params.json --policy CA-18-01 --ring 0 --state enabled --change-record CHG-0042 --out build

Rules it enforces before it writes anything:
  * Every policy starts in report-only unless you pass --state enabled with --change-record.
  * Every rendered policy must exclude the break-glass group.
  * No placeholder token may be left in the output.
  * --ring 0, 1 or 2 limits the all-user policies to that ring and the rings before it.
    --ring 3 (the default) targets everyone the policy covers.
  * Enforced policies are rendered one at a time, so --state enabled needs exactly one --policy.
  * CA-18-03, 04 and 05 target admin roles or the contractors group. Conditional Access adds groups
    and roles together, it cannot intersect them with a ring, so these cannot be enforced below ring 3.
Nothing is written when a rule fails. Older CA-18 files in the output folder are removed first, so a
deploy never picks up a policy from an earlier run.
Standard library only. It writes JSON files, it does not call any API.
"""
import argparse
import copy
import glob
import json
import os
import re
import sys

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


def policy_id(path):
    return "-".join(os.path.basename(path).split("-")[:3])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("params")
    ap.add_argument("--templates", default=os.path.join(os.path.dirname(__file__), "..", "policies"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--ring", type=int, default=3, choices=[0, 1, 2, 3])
    ap.add_argument("--state", default="report-only", choices=["report-only", "enabled"])
    ap.add_argument("--change-record", default="")
    ap.add_argument("--policy", action="append", default=[], metavar="ID",
                    help="render only this policy, for example CA-18-01. Repeat for more than one.")
    args = ap.parse_args()

    if args.state == "enabled" and not args.change_record:
        sys.exit("refusing to render enforced policies without --change-record")
    if args.state == "enabled" and len(args.policy) != 1:
        sys.exit("refusing to enforce more than one policy at a time: pass exactly one --policy, for example --policy CA-18-01")
    if os.path.abspath(args.out) == os.path.abspath(args.templates):
        sys.exit("--out must not be the templates folder")
    templates = {policy_id(p): p for p in sorted(glob.glob(os.path.join(args.templates, "CA-18-*.json")))}
    unknown = [i for i in args.policy if i not in templates]
    if unknown:
        sys.exit(f"unknown policy {', '.join(unknown)}. Known: {', '.join(templates)}")
    params = json.load(open(args.params, encoding="utf-8"))
    problems, rendered = [], []
    for pid, path in templates.items():
        if args.policy and pid not in args.policy:
            continue
        policy = substitute(copy.deepcopy(json.load(open(path, encoding="utf-8"))), params)
        policy = apply_ring(policy, args.ring, params["RING_GROUPS"])
        ring_scoped = policy.pop("_ringScoped", False)
        policy["state"] = REPORT_ONLY if args.state == "report-only" else "enabled"
        name = policy["displayName"]
        if args.state == "enabled" and args.ring < 3 and not ring_scoped:
            problems.append(f"{name}: targets a role or group, not a ring. Enforcing it at ring {args.ring} would hit "
                            "everyone it covers. Enforce it with --ring 3 once every ring is GO")
        if params["BREAKGLASS_GROUP"] not in policy["conditions"]["users"].get("excludeGroups", []):
            problems.append(f"{name}: break-glass group is not excluded")
        if TOKEN.search(json.dumps(policy)):
            problems.append(f"{name}: placeholder left in output")
        rendered.append((os.path.basename(path), policy, args.ring if ring_scoped else 3))
    if problems:
        print("\n".join(problems), file=sys.stderr)
        sys.exit(1)
    os.makedirs(args.out, exist_ok=True)
    for old in glob.glob(os.path.join(args.out, "CA-18-*.json")):
        os.remove(old)
    for filename, policy, ring in rendered:
        with open(os.path.join(args.out, filename), "w", encoding="utf-8") as fh:
            json.dump(policy, fh, indent=2)
            fh.write("\n")
        print(f"{policy['displayName']}: {policy['state']}, ring {ring}")
    print(f"{len(rendered)} policies written to {args.out}")


if __name__ == "__main__":
    main()
