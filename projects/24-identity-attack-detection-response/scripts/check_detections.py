#!/usr/bin/env python3
"""Check the detection catalogue: standard, KQL files, runbooks and sample data agree.

Usage, from the project folder:
    check_detections.py STANDARD [--signins FILE --events FILE --expected FILE --now TIME --watchlists DIR]

Checks:
    CAT-01 every detection has a query file, a runbook and valid MITRE ids and tactics
    CAT-02 the let values at the top of each KQL file match the params in the standard
    CAT-03 each KQL file ends in the columns the rule needs (AlertSeverity, Escalate, entity columns)
    CAT-04 the approval gate in the standard: auto actions are tier 0, approval actions are tier 1 with a command
    CAT-05 every triage query named in an action exists
    CAT-06 the local detector gives exactly the alerts in the expected file on the sample data
Prints a coverage table of MITRE techniques at the end. Exit code 1 when any check fails.
"""
import argparse
import json
import os
import re
import sys

import detect_local
import idlib as lib

TACTICS = {"InitialAccess", "Execution", "Persistence", "PrivilegeEscalation", "DefenseEvasion", "CredentialAccess",
           "Discovery", "LateralMovement", "Collection", "Exfiltration", "CommandAndControl", "Impact"}
TECHNIQUE = re.compile(r"^T\d{4}(\.\d{3})?$")
ISO = re.compile(r"^P(T\d+[MH]|\d+D)$")
LET = re.compile(r"^let\s+(\w+)\s*=\s*(.+?);\s*$", re.M)


def kql_lets(text):
    found = {}
    for name, raw in LET.findall(text):
        if raw.startswith("dynamic(") and raw.endswith(")"):
            try:
                found[name] = json.loads(raw[len("dynamic("):-1])
            except ValueError:
                found[name] = raw
        else:
            found[name] = raw
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("standard")
    ap.add_argument("--signins", default="data/signins.sample.json")
    ap.add_argument("--events", default="data/events.sample.json")
    ap.add_argument("--expected", default="data/expected-alerts.json")
    ap.add_argument("--now", default="2026-12-16T00:00:00Z")
    ap.add_argument("--watchlists", default="watchlists")
    args = ap.parse_args()
    root = os.path.dirname(os.path.dirname(os.path.abspath(args.standard)))
    std = lib.load_json(args.standard)
    results = []

    def record(check, target, ok, detail=""):
        results.append((check, target, ok, detail))

    for det in std["detections"]:
        did = det["id"]
        path = os.path.join(root, det["file"])
        have_file = os.path.exists(path)
        problems = []
        if not have_file:
            problems.append("query file missing")
        if not os.path.exists(os.path.join(root, det["runbook"])):
            problems.append("runbook missing")
        for tech in det["techniques"]:
            if not TECHNIQUE.match(tech):
                problems.append(f"bad technique {tech}")
        for tac in det["tactics"]:
            if tac not in TACTICS:
                problems.append(f"bad tactic {tac}")
        for key in ("frequency", "period"):
            if not ISO.match(det[key]):
                problems.append(f"bad {key} {det[key]}")
        record("CAT-01", did, not problems, "; ".join(problems) or "files, tactics, techniques and schedule are valid")
        if not have_file:
            continue
        text = open(path, encoding="utf-8").read()
        lets = kql_lets(text)
        bad = []
        for key, value in lib.params(std, did).items():
            want = value if isinstance(value, list) else str(value)
            if key not in lets:
                bad.append(f"{key} not set in the query")
            elif lets[key] != want:
                bad.append(f"{key}: query has {lets[key]!r}, standard has {want!r}")
        record("CAT-02", did, not bad, "; ".join(bad) or f"{len(det['params'])} let value(s) match")
        cols = ["AlertSeverity", "Escalate"] + [m["columnName"] for e in det["entities"] for m in e["fieldMappings"]]
        tail = text[text.rindex("| project"):]
        missing = [c for c in cols if c not in tail]
        record("CAT-03", did, not missing, ("missing in final project: " + ", ".join(missing)) if missing else "rule columns present")

    problems = []
    for det in std["detections"]:
        for name in det["response"]["auto"]:
            if name not in std["actions"] or std["actions"][name]["tier"] != 0:
                problems.append(f'{det["id"]}: {name} is not a tier 0 action')
        for name in det["response"]["approval"] + det["response"]["approval_if_escalate"]:
            act = std["actions"].get(name)
            if not act or act["tier"] != 1 or not act["command"]:
                problems.append(f'{det["id"]}: {name} is not a tier 1 action with a command')
    for name, act in std["actions"].items():
        if act["tier"] == 1 and not any(name in d["response"]["approval"] + d["response"]["approval_if_escalate"] for d in std["detections"]):
            problems.append(f"{name} is tier 1 but no detection uses it")
    record("CAT-04", "approval gate", not problems, "; ".join(problems) or "tier 0 actions run on their own, every tier 1 action needs approval")

    triage = sorted({m for a in std["actions"].values() for m in re.findall(r"queries/(T-\d\d-[\w-]+\.kql)", a["command"])})
    absent = [t for t in triage if not os.path.exists(os.path.join(root, "queries", t))]
    record("CAT-05", "triage queries", not absent, ("missing: " + ", ".join(absent)) if absent else f"{len(triage)} triage query file(s) exist")

    signins, events = lib.load_json(args.signins), lib.load_json(args.events)
    alerts = detect_local.run(std, signins, events, lib.watchlists(args.watchlists), lib.parse_time(args.now))
    got = [{"id": a["id"], "severity": a["severity"], "escalate": a["escalate"], "entity": a["entity"]} for a in alerts]
    want = lib.load_json(args.expected)
    record("CAT-06", "sample data", got == want,
           f"{len(got)} alert(s) match the expected file" if got == want else f"got {len(got)}, expected {len(want)}; they differ")

    lib.print_table(["CHECK", "TARGET", "RESULT", "DETAIL"],
                    [(c, t, "PASS" if ok else "FAIL", d) for c, t, ok, d in results])
    print()
    cover = {}
    for det in std["detections"]:
        for tech in det["techniques"]:
            cover.setdefault(tech, []).append(det["id"])
    lib.print_table(["TECHNIQUE", "DETECTIONS"], [(k, ", ".join(v)) for k, v in sorted(cover.items())])
    failed = sum(1 for r in results if not r[2])
    print(f"\n{len(results) - failed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
