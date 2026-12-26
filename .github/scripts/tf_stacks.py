#!/usr/bin/env python3
"""Pick Terraform stacks for a workflow run and print a GitHub Actions matrix.

Usage:
  tf_stacks.py all                      every stack
  tf_stacks.py changed <files.txt>      stacks whose project folder has a changed file
  tf_stacks.py drift                    stacks with drift enabled, one entry per customer where that applies
  tf_stacks.py one <STACK_ID> [CUSTOMER]  a single stack, CUSTOMER is required when per_customer is true

Prints JSON: {"include": [...], "count": N}. Each entry has "state", the name of its state file and of
its TFVARS_ secret: the stack ID, plus the customer when the stack is deployed once per customer. A change under .github/ or to
.tflint.hcl selects every stack, because it can affect all of them.
Also checks the registry: unique IDs, valid secret-style IDs, paths that exist
and contain .tf files, Terraform root folders that are missing from it, and that
the stack menu of the terraform-deploy workflow lists every stack.
"""
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
REGISTRY = os.path.join(ROOT, ".github", "terraform-stacks.json")
CUSTOMER = re.compile(r"[A-Z0-9]{2,30}")
DEPLOY = os.path.join(ROOT, ".github", "workflows", "terraform-deploy.yml")


def load():
    stacks = json.load(open(REGISTRY, encoding="utf-8"))["stacks"]
    problems = []
    ids = [s["id"] for s in stacks]
    if len(ids) != len(set(ids)):
        problems.append("duplicate stack IDs")
    for s in stacks:
        if not re.fullmatch(r"[A-Z0-9_]+", s["id"]):
            problems.append(f"{s['id']}: IDs must be upper case letters, digits and underscores")
        full = os.path.join(ROOT, s["path"])
        if not os.path.isdir(full) or not any(f.endswith(".tf") for f in os.listdir(full)):
            problems.append(f"{s['id']}: {s['path']} has no .tf files")
        if s["cloud"] not in ("azure", "aws", "gcp"):
            problems.append(f"{s['id']}: unknown cloud {s['cloud']}")
        customers = s.get("customers", [])
        for c in customers:
            if not CUSTOMER.fullmatch(c):
                problems.append(f"{s['id']}: customer {c!r} must be upper case letters and digits")
        if customers and not s.get("per_customer"):
            problems.append(f"{s['id']}: lists customers but per_customer is not true")
        if s.get("per_customer") and s.get("drift") and not customers:
            problems.append(f"{s['id']}: drift is on but no customers are listed")
    known = {os.path.normpath(s["path"]).replace(os.sep, "/") for s in stacks}
    for dirpath, _, files in os.walk(os.path.join(ROOT, "projects")):
        rel = os.path.normpath(os.path.relpath(dirpath, ROOT)).replace(os.sep, "/")
        if "/modules/" in rel + "/" or "/.terraform" in rel:
            continue
        if any(f.endswith(".tf") for f in files) and rel not in known:
            problems.append(f"{rel} has .tf files but is not in the registry")
    menu = set(re.findall(r"^ {10}- ([A-Z0-9_]+)$", open(DEPLOY, encoding="utf-8").read(), re.M))
    for missing in sorted(set(ids) - menu):
        problems.append(f"{missing} is not in the stack menu of terraform-deploy.yml")
    for extra in sorted(menu - set(ids)):
        problems.append(f"{extra} is in the stack menu of terraform-deploy.yml but not in the registry")
    if problems:
        for p in problems:
            print("PROBLEM:", p, file=sys.stderr)
        sys.exit(1)
    return stacks


def with_state(stack, customer=None):
    return {**stack, "state": f"{stack['id']}_{customer}" if customer else stack["id"]}


def project_of(path):
    parts = path.split("/")
    return "/".join(parts[:2]) if parts[0] == "projects" and len(parts) > 1 else None


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    stacks = load()
    mode = sys.argv[1]
    if mode == "all":
        chosen = stacks
    elif mode == "drift":
        chosen = [with_state(s, c) for s in stacks if s.get("drift")
                  for c in (s["customers"] if s.get("per_customer") else [None])]
    elif mode == "one":
        chosen = [s for s in stacks if s["id"] == sys.argv[2]]
        if not chosen:
            print(f"unknown stack {sys.argv[2]}", file=sys.stderr)
            return 1
        customer = sys.argv[3] if len(sys.argv) > 3 else ""
        if chosen[0].get("per_customer") and not CUSTOMER.fullmatch(customer):
            print(f"{sys.argv[2]} is deployed once per customer. Name the customer in upper case letters and digits, "
                  "for example CONTOSO, so it gets its own state file.", file=sys.stderr)
            return 1
        if customer and not chosen[0].get("per_customer"):
            print(f"{sys.argv[2]} is not deployed per customer, leave the customer empty", file=sys.stderr)
            return 1
        chosen = [with_state(chosen[0], customer)]
    elif mode == "changed":
        files = [l.strip() for l in open(sys.argv[2], encoding="utf-8") if l.strip()]
        if any(f.startswith(".github/") or f == ".tflint.hcl" for f in files):
            chosen = stacks
        else:
            projects = {project_of(f) for f in files} - {None}
            chosen = [s for s in stacks if project_of(s["path"]) in projects]
    else:
        print(__doc__)
        return 2
    print(json.dumps({"include": chosen, "count": len(chosen)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
