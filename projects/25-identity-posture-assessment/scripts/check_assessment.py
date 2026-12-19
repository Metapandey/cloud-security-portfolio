#!/usr/bin/env python3
"""Check that the assessment kit agrees with itself.

Usage, from the project folder:
    check_assessment.py STANDARD [--export FILE --expected FILE]

Checks:
    CHK-01 every control has a known domain, severity, check, framework references, owner, fix and effort
    CHK-02 control IDs are unique, match their domain prefix, and every check name has code behind it
    CHK-03 every evidence query named in a control exists in queries/
    CHK-04 the standard names every domain used, and every wave name exists for every severity
    CHK-05 the collector script writes every top-level section the checks read
    CHK-06 the assessment gives exactly the statuses in the expected file on the sample export
    CHK-07 every runbook and template named in the README of the folder exists
Exit code 1 when any check fails. Standard library only.
"""
import argparse
import json
import os
import re
import sys

import assess

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ISO = re.compile(r"^A\.\d{1,2}\.\d{1,2}$")
SOC2 = re.compile(r"^CC\d\.\d$")
HIPAA = re.compile(r"^164\.\d{3}\(\w\)(\(\d\))?$")
SECTIONS = ["breakGlass", "monitoring", "users", "conditionalAccess", "roles", "accessReviews",
            "externalCollaboration"]


def run(std, export_path, expected_path):
    results = []

    def add(code, target, ok, detail):
        results.append((code, target, "PASS" if ok else "FAIL", detail))

    controls = std["controls"]
    seen = set()
    for c in controls:
        problems = []
        if c["domain"] not in std["domains"]:
            problems.append("unknown domain")
        if c["severity"] not in std["scoring"]["severityWeight"]:
            problems.append("unknown severity")
        if c["check"] not in assess.CHECKS:
            problems.append("unknown check")
        fw = c.get("frameworks", {})
        if not fw.get("iso27001") or not all(ISO.match(x) for x in fw["iso27001"]):
            problems.append("bad ISO 27001 reference")
        if not fw.get("soc2") or not all(SOC2.match(x) for x in fw["soc2"]):
            problems.append("bad SOC 2 reference")
        if not fw.get("hipaa") or not all(HIPAA.match(x) for x in fw["hipaa"]):
            problems.append("bad HIPAA reference")
        for key in ("owner", "fix", "requirement", "title"):
            if not c.get(key):
                problems.append(f"missing {key}")
        if not isinstance(c.get("effort_days"), int) or c["effort_days"] < 1:
            problems.append("effort_days must be a whole number of days")
        add("CHK-01", c["id"], not problems, "complete" if not problems else ", ".join(problems))
        ok = c["id"] not in seen and c["id"].split("-")[0] == c["domain"]
        seen.add(c["id"])
        add("CHK-02", c["id"], ok, "unique and matches its domain" if ok else "duplicate or wrong prefix")
        if c.get("query"):
            path = os.path.join(ROOT, "queries", c["query"])
            add("CHK-03", c["id"], os.path.exists(path), c["query"])
    add("CHK-04", "domains and waves", set(std["waves"]) == set(std["scoring"]["severityWeight"]),
        f"{len(std['domains'])} domains, {len(std['waves'])} waves")

    collector = os.path.join(ROOT, "scripts", "collect-export.ps1")
    text = open(collector, encoding="utf-8").read() if os.path.exists(collector) else ""
    missing = [s for s in SECTIONS if s not in text]
    add("CHK-05", "collector", not missing, "writes all sections" if not missing else "missing " + ", ".join(missing))

    if export_path and expected_path:
        with open(export_path, encoding="utf-8") as h:
            data = json.load(h)
        with open(expected_path, encoding="utf-8") as h:
            expected = json.load(h)
        got = {f["id"]: f["status"] for f in assess.assess(std, data)["findings"]}
        want = {f["id"]: f["status"] for f in expected["findings"]}
        diff = sorted(k for k in set(got) | set(want) if got.get(k) != want.get(k))
        add("CHK-06", "sample data", not diff,
            f"{len(got)} statuses match the expected file" if not diff else "differs: " + ", ".join(diff))

    named = set()
    readme = os.path.join(ROOT, "README.md")
    if os.path.exists(readme):
        named = set(re.findall(r"`((?:runbooks|templates)/[\w.-]+)`", open(readme, encoding="utf-8").read()))
    gone = sorted(n for n in named if not os.path.exists(os.path.join(ROOT, n)))
    add("CHK-07", "README paths", not gone, f"{len(named)} runbook and template paths exist" if not gone
        else "missing " + ", ".join(gone))
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("standard")
    ap.add_argument("--export")
    ap.add_argument("--expected")
    args = ap.parse_args()
    with open(args.standard, encoding="utf-8") as h:
        std = json.load(h)
    results = run(std, args.export, args.expected)
    # Print one summary line per control-level check family to keep the output short.
    rows = []
    for code in sorted({r[0] for r in results}):
        group = [r for r in results if r[0] == code]
        bad = [r for r in group if r[2] == "FAIL"]
        if bad:
            rows.extend([[r[0], r[1], r[2], r[3]] for r in bad])
        elif len(group) > 1:
            rows.append([code, f"{len(group)} items", "PASS", group[0][3] if code in ("CHK-04",) else "all items pass"])
        else:
            rows.append([code, group[0][1], "PASS", group[0][3]])
    print(assess.table(rows, ["CHECK", "TARGET", "RESULT", "DETAIL"]))
    failed = sum(1 for r in results if r[2] == "FAIL")
    print(f"\n{len(results) - failed} passed, {failed} failed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
