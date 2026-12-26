#!/usr/bin/env python3
"""Run a build made by render_apps.py. Dry run by default.

Usage:
  apply_build.py DIR            list every call in order, call nothing
  apply_build.py DIR --apply    create everything with `az rest`

Refused when the build holds the EXAMPLE_IDS marker, when an environment variable a step needs
is missing, and when an application with the same display name already exists.

Each finished step is written to applied.json in the build folder with the IDs it returned. If a step
fails, fix the cause and run the same command again: finished steps are skipped and nothing is created
twice. Throttling, and objects Entra ID has created but cannot find yet, are retried. Needs `az login` with consent for
Application.ReadWrite.All, Policy.ReadWrite.Authorization, Policy.ReadWrite.CrossTenantAccess
and Synchronization.ReadWrite.All. Standard library only.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time

BASE = "https://graph.microsoft.com/v1.0"
TOKEN = re.compile(r"\{\{([^}]+)\}\}")
STATE = "applied.json"
# Both answers mean the call changed nothing, so sending it again is safe. A timeout or a 5xx is not
# in the list on purpose: the object may exist, and a second POST would create a duplicate.
RETRY = re.compile(r"Too Many Requests|TooManyRequests|Request_ResourceNotFound", re.I)
WAITS = [5, 10, 20, 40]


def az(method, url, body_path=None):
    cmd = ["az", "rest", "--method", method, "--url", url, "--output", "json"]
    if body_path:
        cmd += ["--headers", "Content-Type=application/json", "--body", f"@{body_path}"]
    for wait in WAITS + [None]:
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0 or wait is None or not RETRY.search(res.stderr):
            break
        print(f"  waiting {wait}s, then trying again")
        time.sleep(wait)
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


def fingerprint(d, manifest):
    """Changes when the manifest or any request body changes, so old progress is never used for a new build."""
    h = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode())
    for s in manifest["order"]:
        with open(os.path.join(d, s["body"]), "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()


def load_state(d, build):
    path = os.path.join(d, STATE)
    if not os.path.exists(path):
        return {"build": build, "done": 0, "variables": {}}
    with open(path, encoding="utf-8") as fh:
        state = json.load(fh)
    if state["build"] != build:
        sys.exit(f"refusing to apply: {STATE} was written for a different version of this build")
    return state


def save_state(d, state):
    path = os.path.join(d, STATE)
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=2)
        fh.write("\n")
    os.replace(path + ".tmp", path)


def created_names(d, steps):
    """Display names of the applications that finished steps created (the steps that return an application ID)."""
    names = set()
    for s in steps:
        if any(var.endswith(".applicationId") for var in s["capture"]):
            with open(os.path.join(d, s["body"]), encoding="utf-8") as fh:
                names.add(json.load(fh)["displayName"])
    return names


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
    state = load_state(d, fingerprint(d, manifest))
    steps, done = manifest["order"], state["done"]
    if done == len(steps):
        print(f"nothing to do: all {done} steps were applied already, see {STATE}")
        return
    if done:
        print(f"continuing after step {done} of {len(steps)}")
    mine = created_names(d, steps[:done])
    for name in manifest["displayNames"]:
        if name in mine:
            continue
        found = az("GET", f"{BASE}/applications?$filter=displayName eq '{name}'&$select=id").get("value", [])
        if found:
            sys.exit(f"refusing to apply: an application named '{name}' already exists ({found[0]['id']})")

    variables = state["variables"]
    with tempfile.TemporaryDirectory() as tmp:
        for s in steps[done:]:
            try:
                body = substitute(open(os.path.join(d, s["body"]), encoding="utf-8").read(), variables)
                json.loads(body)
                path = tmp + "/body.json"
                open(path, "w", encoding="utf-8").write(body)
                resp = az(s["method"], BASE + substitute(s["path"], variables), path)
                for var, dotted in s["capture"].items():
                    variables[var] = dig(resp, dotted)
                state["done"] += 1
                save_state(d, state)
                print(f"done: {s['desc']}")
            except (KeyError, RuntimeError, json.JSONDecodeError) as err:
                print(f"FAILED at: {s['desc']}\n  {err}", file=sys.stderr)
                print("fix the cause and run the same command again, finished steps are skipped", file=sys.stderr)
                if variables:
                    print("created so far, remove these by hand only if you give up on this build:", file=sys.stderr)
                    for k, v in variables.items():
                        print(f"  {k} = {v}", file=sys.stderr)
                sys.exit(1)


if __name__ == "__main__":
    main()
