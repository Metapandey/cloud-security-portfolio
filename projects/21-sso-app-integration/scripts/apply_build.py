#!/usr/bin/env python3
"""Run a build made by render_apps.py. Dry run by default.

Usage:
  apply_build.py DIR            list every call in order, call nothing
  apply_build.py DIR --apply    create everything with `az rest`

Refused when the build holds the EXAMPLE_IDS marker, when an environment variable a step needs
is missing, and when an application with the same display name already exists. If a step fails
the IDs created so far are printed so they can be cleaned up. Needs `az login` with consent for
Application.ReadWrite.All, Policy.ReadWrite.Authorization, Policy.ReadWrite.CrossTenantAccess
and Synchronization.ReadWrite.All. Standard library only.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

BASE = "https://graph.microsoft.com/v1.0"
TOKEN = re.compile(r"\{\{([^}]+)\}\}")


def az(method, url, body_path=None):
    cmd = ["az", "rest", "--method", method, "--url", url, "--output", "json"]
    if body_path:
        cmd += ["--headers", "Content-Type=application/json", "--body", f"@{body_path}"]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip().splitlines()[-1] if res.stderr.strip() else "az rest failed")
    return json.loads(res.stdout) if res.stdout.strip() else {}


def substitute(text, variables):
    def one(m):
        name = m.group(1)
        if name.startswith("env:"):
            val = os.environ.get(name[4:])
            if val is None:
                raise KeyError(f"environment variable {name[4:]} is not set")
            return json.dumps(val)[1:-1]
        if name not in variables:
            raise KeyError(f"no captured value for {name}")
        return variables[name]
    return TOKEN.sub(one, text)


def dig(obj, dotted):
    for part in dotted.split("."):
        obj = obj[part]
    return obj


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    apply = "--apply" in sys.argv
    if len(args) != 1:
        sys.exit(__doc__)
    d = args[0]
    mpath = os.path.join(d, "manifest.json")
    if not os.path.isfile(mpath):
        sys.exit(f"no manifest.json in {d}, run render_apps.py first")
    manifest = json.load(open(mpath, encoding="utf-8"))
    if os.path.exists(os.path.join(d, "LAB")):
        print("note: LAB build, " + open(os.path.join(d, "LAB")).read().strip())

    if not apply:
        for s in manifest["order"]:
            print(f"dry run: {s['method']} {BASE}{s['path']}  <- {s['body']}  ({s['desc']})")
        for name in manifest["env"]:
            print(f"dry run: needs environment variable {name} ({'set' if name in os.environ else 'not set'})")
        return

    if os.path.exists(os.path.join(d, "EXAMPLE_IDS")):
        sys.exit("refusing to apply: the build holds the example IDs. Put your own IDs in params.json and render again.")
    missing = [n for n in manifest["env"] if n not in os.environ]
    if missing:
        sys.exit("refusing to apply: environment variable(s) not set: " + ", ".join(missing))
    for name in manifest["displayNames"]:
        found = az("GET", f"{BASE}/applications?$filter=displayName eq '{name}'&$select=id").get("value", [])
        if found:
            sys.exit(f"refusing to apply: an application named '{name}' already exists ({found[0]['id']})")

    variables = {}
    with tempfile.TemporaryDirectory() as tmp:
        for s in manifest["order"]:
            try:
                body = substitute(open(os.path.join(d, s["body"]), encoding="utf-8").read(), variables)
                json.loads(body)
                path = tmp + "/body.json"
                open(path, "w", encoding="utf-8").write(body)
                resp = az(s["method"], BASE + substitute(s["path"], variables), path)
                for var, dotted in s["capture"].items():
                    variables[var] = dig(resp, dotted)
                print(f"done: {s['desc']}")
            except (KeyError, RuntimeError, json.JSONDecodeError) as err:
                print(f"FAILED at: {s['desc']}\n  {err}", file=sys.stderr)
                if variables:
                    print("created so far, remove these by hand if you do not retry:", file=sys.stderr)
                    for k, v in variables.items():
                        print(f"  {k} = {v}", file=sys.stderr)
                sys.exit(1)


if __name__ == "__main__":
    main()
