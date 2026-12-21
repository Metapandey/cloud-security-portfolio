#!/usr/bin/env python3
"""Check that the baseline kit agrees with itself.

Usage, from the project folder:
    validate_baseline.py STANDARD

Checks:
    CHK-01 every control has the fields, a known area, severity, rule type, owner and framework references
    CHK-02 control IDs are unique and match their area prefix
    CHK-03 every setting a control reads is written by export-settings.ps1 and is in the sample export
    CHK-04 controls marked scripted appear in apply-baseline.ps1, and manual ones do not
    CHK-05 every query named in a control exists in queries/
    CHK-06 the exception policy is complete and the sample register has every required column
    CHK-07 the checker gives exactly the statuses in data/expected-results.json on the sample data
    CHK-08 every path in the README exists
    CHK-09 no text file in the folder contains a long dash
Exit code 1 when any check fails. Standard library only.
"""
import csv
import datetime as dt
import json
import os
import re
import sys

import check_baseline as cb

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ISO = re.compile(r"^A\.\d{1,2}\.\d{1,2}$")
SOC2 = re.compile(r"^CC\d\.\d$")
HIPAA = re.compile(r"^164\.\d{3}\(\w\)(\(\d\))?$")
RULES = {"eq", "in", "empty", "lte", "gte", "contains_all", "order_lte", "any_true"}
FIELDS = ["id", "area", "title", "severity", "path", "rule", "expected", "why", "frameworks", "fix", "apply",
          "effortDays", "rollout", "owner", "queries"]
# Settings the sample export leaves out on purpose, to show NOT CHECKED.
OMITTED_ON_PURPOSE = {"audit.signInLogsToWorkspace"}
AS_OF = dt.date(2026, 12, 14)


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def main(path):
    std = json.load(open(path, encoding="utf-8"))
    controls = std["controls"]
    export = json.loads(read("data", "m365-settings.sample.json"))
    collector, applier = read("scripts", "export-settings.ps1"), read("scripts", "apply-baseline.ps1")
    results = []

    def add(code, target, bad, detail_ok):
        results.append((code, target, "FAIL" if bad else "PASS", "; ".join(bad) if bad else detail_ok))

    bad = []
    for c in controls:
        miss = [f for f in FIELDS if f not in c]
        if miss:
            bad.append(f"{c.get('id', '?')} lacks {','.join(miss)}")
            continue
        if c["area"] not in std["areas"] or c["severity"] not in std["scoring"]["severityWeight"]:
            bad.append(f"{c['id']} area or severity unknown")
        if c["rule"]["type"] not in RULES or c["apply"] not in ("scripted", "manual"):
            bad.append(f"{c['id']} rule type or apply value unknown")
        if c["rollout"] not in ("safe", "staged"):
            bad.append(f"{c['id']} rollout must be safe or staged")
        fw = c["frameworks"]
        if not (fw["iso27001"] and all(ISO.match(x) for x in fw["iso27001"])):
            bad.append(f"{c['id']} ISO reference")
        if not (fw["soc2"] and all(SOC2.match(x) for x in fw["soc2"])):
            bad.append(f"{c['id']} SOC 2 reference")
        if not (fw["hipaa"] and all(HIPAA.match(x) for x in fw["hipaa"])):
            bad.append(f"{c['id']} HIPAA reference")
    add("CHK-01", f"{len(controls)} controls", bad, "all controls complete")

    ids = [c["id"] for c in controls]
    bad = [f"duplicate {i}" for i in set(ids) if ids.count(i) > 1]
    bad += [f"{c['id']} prefix" for c in controls if c["id"].rsplit("-", 1)[0] != c["area"]]
    add("CHK-02", f"{len(std['areas'])} areas", bad, "IDs unique and prefixed")

    bad = []
    for c in controls:
        paths = list(c["rule"].get("paths", [])) + [c["path"]]
        if c["rule"].get("ref"):
            paths.append(c["rule"]["ref"])
        if c["rule"].get("when"):
            paths.append(c["rule"]["when"]["path"])
        for p in paths:
            if p.count(".") == 0:
                continue
            leaf = p.split(".")[-1]
            if leaf not in collector:
                bad.append(f"{c['id']} {p} not in collector")
            if not cb.lookup(export, p)[0] and p not in OMITTED_ON_PURPOSE:
                bad.append(f"{c['id']} {p} not in sample")
    add("CHK-03", "collector and sample", bad, "every setting is collected and sampled")

    bad = []
    for c in controls:
        in_script = f"'{c['id']}'" in applier
        if c["apply"] == "scripted" and not in_script:
            bad.append(f"{c['id']} marked scripted but not in apply-baseline.ps1")
        if c["apply"] == "manual" and in_script:
            bad.append(f"{c['id']} marked manual but scripted")
    add("CHK-04", "apply-baseline.ps1", bad, f"{sum(c['apply'] == 'scripted' for c in controls)} scripted, "
        f"{sum(c['apply'] == 'manual' for c in controls)} manual")

    files = os.listdir(os.path.join(ROOT, "queries"))
    names = {q for c in controls for q in c["queries"]}
    bad = [f"{q} missing" for q in sorted(names) if not any(f.startswith(q + "-") for f in files)]
    add("CHK-05", f"{len(names)} query ids", bad, "all named queries exist")

    pol = std["exceptionPolicy"]
    with open(os.path.join(ROOT, "data", "exception-register.sample.csv"), newline="", encoding="utf-8") as fh:
        cols = csv.DictReader(fh).fieldnames
    bad = [f"register lacks {f}" for f in pol["requiredFields"] if f not in cols]
    bad += ["policy needs maxDays and warnDays"] if not (pol.get("maxDays") and pol.get("warnDays")) else []
    add("CHK-06", "exception policy", bad, f"{len(pol['requiredFields'])} required fields, max {pol['maxDays']} days")

    rows = cb.load_exceptions(os.path.join(ROOT, "data", "exception-register.sample.csv"))
    findings, _ = cb.run(std, export, rows, AS_OF)
    expected = json.loads(read("data", "expected-results.json"))
    got = {f["id"]: f["status"] for f in findings}
    bad = [f"{k} {got.get(k)} != {v}" for k, v in expected.items() if got.get(k) != v]
    bad += [f"{k} not in expected file" for k in got if k not in expected]
    add("CHK-07", "sample results", bad, f"{len(got)} statuses match the expected file")

    readme = os.path.join(ROOT, "README.md")
    bad = []
    if os.path.exists(readme):
        text = read("README.md")
        for p in sorted(set(re.findall(r"`((?:runbooks|templates|docs|queries|scripts|config|data)/[A-Za-z0-9_./-]+)`", text))):
            if p.endswith("/") or "." not in p.rsplit("/", 1)[-1]:
                continue  # a folder or a shorthand such as queries/Q-01
            if not os.path.exists(os.path.join(ROOT, p)):
                bad.append(f"{p} missing")
    add("CHK-08", "README paths", bad, "every path in the README exists")

    bad = []
    for base, _, fs in os.walk(ROOT):
        for f in fs:
            if f.endswith((".md", ".json", ".py", ".ps1", ".kql", ".csv", ".sh", ".svg")):
                with open(os.path.join(base, f), encoding="utf-8") as fh:
                    body = fh.read()
                if "\u2014" in body or "\u2013" in body:
                    bad.append(os.path.relpath(os.path.join(base, f), ROOT))
    add("CHK-09", "long dashes", bad, "none found")

    print(cb.table([list(r) for r in results], ["CHECK", "TARGET", "RESULT", "DETAIL"]))
    failed = sum(1 for r in results if r[2] == "FAIL")
    print(f"\n{len(results) - failed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
