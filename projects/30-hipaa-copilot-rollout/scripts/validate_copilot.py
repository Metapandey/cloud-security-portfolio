#!/usr/bin/env python3
"""Fail when the standard, the scripts, the sample data and the README stop agreeing.

Usage: validate_copilot.py    (from anywhere, no arguments)

Exit code 1 when a check fails. Standard library only.
"""
import csv
import datetime as dt
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_copilot as cc  # noqa: E402
import copilot_tests as ct  # noqa: E402
import make_sample_data as msd  # noqa: E402
import ring_gate as rg  # noqa: E402

ROOT = msd.ROOT
AS_OF = dt.date(2026, 12, 14)
FIELDS = ("id", "area", "title", "severity", "test", "why", "frameworks", "fix", "apply", "rollout", "owner", "queries")
REFS = {"iso27001": r"A\.[5-8]\.\d{1,2}", "soc2": r"CC[1-9]\.\d", "hipaa": r"164\.\d{3}(\([A-Za-z0-9]+\))*"}


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def main():
    std = json.loads(read("config", "copilot-hipaa-standard.json"))
    controls, rules = std["controls"], std["copilotRules"]
    export = json.loads(read("data", "copilot-export.sample.json"))
    cases = json.loads(read("data", "copilot-test-cases.sample.json"))["cases"]
    publisher, collector = read("scripts", "publish-copilot.ps1"), read("scripts", "export-copilot-config.ps1")
    ideal = msd.ideal_export(std)
    results = []

    def add(target, bad, ok):
        results.append([f"CHK-{len(results) + 1:02d}", target, "FAIL" if bad else "PASS", "; ".join(bad[:3]) if bad else ok])

    bad = []
    for c in controls:
        bad += [f"{c.get('id')} lacks {f}" for f in FIELDS if f not in c]
        if c["area"] not in std["areas"] or c["severity"] not in cc.ORDER or c["test"]["op"] not in cc.OPS:
            bad.append(f"{c['id']} area, severity or test")
        for name, pattern in REFS.items():
            if not c["frameworks"][name] or not all(re.fullmatch(pattern, x) for x in c["frameworks"][name]):
                bad.append(f"{c['id']} {name} reference")
    ids = [c["id"] for c in controls]
    bad += [f"duplicate {i}" for i in set(ids) if ids.count(i) > 1]
    add(f"{len(controls)} controls", bad, "complete and unique")

    rights = set(std["label"]["staffRights"]) & set(std["label"]["forbiddenRights"])
    bad = [f"the label gives {r}" for r in sorted(rights)]
    bad += [f"{s['id']} has no supporting words" for s in std["sensitiveInfoTypes"] if not s["keywords"]]
    if {r["id"] for r in rules} != {"CR-1", "CR-2", "CR-3", "CR-4"}:
        bad.append("the four Copilot rules are not all there")
    add(f"{len(std['sensitiveInfoTypes'])} types, 1 label, {len(rules)} rules", bad, "the design does not contradict itself")

    findings, _ = cc.run(std, ideal, [], AS_OF)
    bad = [f"{f['id']} {f['status']}" for f in findings if f["status"] != "PASS"]
    add("ideal tenant", bad, f"passes all {len(findings)} controls")

    # A control that cannot fail proves nothing, so break each setting once.
    bad = []
    for c in controls:
        broken = json.loads(json.dumps(ideal))
        *parents, leaf = c["test"]["path"].split(".")
        node = broken
        for key in parents:
            node = node[key]
        want = c["test"]["value"]
        node[leaf] = {"is": "wrong", "max": (want or 0) + 1 if c["test"]["op"] == "max" else 0, "min": 0, "has": [],
                      "lacks": want, "has_types": [], "enforced": {"mode": "Missing"}}[c["test"]["op"]]
        got, _ = cc.run(std, broken, [], AS_OF)
        if next(f for f in got if f["id"] == c["id"])["status"] != "FAIL":
            bad.append(f"{c['id']} did not fail")
    add("broken tenants", bad, f"each of the {len(controls)} controls fails when its setting is wrong")

    findings, register = cc.run(std, export, cc.load_exceptions(os.path.join(ROOT, "data", "exception-register.sample.csv")), AS_OF)
    expected = json.loads(read("data", "expected-results.json"))
    got = {"controls": {f["id"]: f["status"] for f in findings}, "exceptions": {r["exception_id"]: r["state"] for r in register}}
    bad = [f"{k} {got[p].get(k)}, expected {v}" for p in got for k, v in expected[p].items() if got[p].get(k) != v]
    bad += [f"{k} is not in the expected file" for p in got for k in got[p] if k not in expected[p]]
    add("sample tenant", bad, "every status matches the expected file")

    bad = []
    if export != msd.sample_export(std):
        bad.append("copilot-export.sample.json is not what make_sample_data.py writes")
    for name, rows in (("exception-register.sample.csv", msd.EXCEPTIONS), ("ring-metrics.sample.csv", msd.RINGS)):
        if list(csv.reader(read("data", name).splitlines())) != rows:
            bad.append(f"{name} is not what make_sample_data.py writes")
    add("sample files", bad, "match the generator")

    res = ct.run(std, cases)
    bad = [f"{r['id']} {r['status']}" for r in res if r["status"] in ("FAIL", "GAP CLOSED")]
    add(f"{len(cases)} test cases", bad, f"{sum(r['status'] == 'PASS' for r in res)} pass, {sum(r['status'] == 'KNOWN GAP' for r in res)} known gap")

    # Take each rule away. At least one case must notice.
    bad = []
    for r in rules:
        less = json.loads(json.dumps(std))
        less["copilotRules"] = [x for x in less["copilotRules"] if x["id"] != r["id"]]
        if not any(x["status"] == "FAIL" for x in ct.run(less, cases)):
            bad.append(f"no case notices that {r['id']} is gone")
    add("rules taken away", bad, "a test case fails for every missing rule")

    rows = [dict(zip(msd.RINGS[0], r)) for r in msd.RINGS[1:]]
    got = [r["result"] for r in rg.decide(std["ringGates"], rows)]
    bad = [] if got == ["GO", "GO", "HOLD", "WAIT"] else [f"rings gave {got}"]
    if rg.decide(std["ringGates"], [{**rows[0], "phi_leaks": ""}])[0]["result"] != "HOLD":
        bad.append("an empty value does not hold the ring")
    add("ring gate", bad, "GO, GO, HOLD, WAIT, and an empty value holds")

    leaves = {k for v in ideal.values() if isinstance(v, dict) for k in v} - {"id", "CR-1", "CR-2", "CR-3", "CR-4"}
    bad = [f"{k} is not collected" for k in sorted(leaves) if k not in collector]
    for c in controls:
        if (c["apply"] == "script") != c["fix"].startswith("publish-copilot.ps1"):
            bad.append(f"{c['id']} fix and apply disagree")
        for switch in re.findall(r"-([A-Z][A-Za-z]+)", c["fix"]) if c["apply"] == "script" else []:
            if f"${switch}" not in publisher:
                bad.append(f"{c['id']} names -{switch}, which the script does not have")
    add("PowerShell scripts", bad, "collect every setting and have every switch")

    files = [os.path.basename(f) for f in glob.glob(os.path.join(ROOT, "queries", "*.kql"))]
    named = {q for c in controls for q in c["queries"]}
    bad = [f"{q} is missing" for q in sorted(named) if not any(f.startswith(q) for f in files)]
    bad += [f"{f} is not used by a control" for f in files if f[:4] not in named]
    add(f"{len(files)} queries", bad, "every query belongs to a control")

    bad = []
    for path in glob.glob(os.path.join(ROOT, "**", "*.md"), recursive=True):
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        for p in set(re.findall(r"`((?:runbooks|templates|docs|queries|scripts|config|data)/[A-Za-z0-9_./-]+\.[a-z0-9]+)`", text)):
            if not os.path.exists(os.path.join(ROOT, p)):
                bad.append(f"{os.path.basename(path)} names {p}")
    add("file names in the guides", bad, "every file exists")

    bad = []
    for path in glob.glob(os.path.join(ROOT, "**", "*.*"), recursive=True):
        if "__pycache__" not in path:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            if "\u2014" in text or "\u2013" in text:
                bad.append(os.path.relpath(path, ROOT))
    add("long dashes", bad, "none found")

    print(cc.table(results, ["CHECK", "TARGET", "RESULT", "DETAIL"]))
    failed = sum(r[2] == "FAIL" for r in results)
    print(f"\n{len(results) - failed} passed, {failed} failed")
    return int(failed > 0)


if __name__ == "__main__":
    sys.exit(main())
