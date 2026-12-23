#!/usr/bin/env python3
"""Check that the label kit agrees with itself.

Usage, from the project folder:
    validate_labels.py STANDARD

Checks:
    CHK-01 every control has the fields, a known area, severity, apply value, framework references and a check function
    CHK-02 control IDs are unique and match their area prefix, and every check function belongs to a control
    CHK-03 the taxonomy, policies, sensitive information types and auto-labeling rules agree with each other
    CHK-04 the collector reads every setting that the sample export holds
    CHK-05 controls applied at tenant level are in publish-labels.ps1, and manual ones are not
    CHK-06 every query named in a control exists in queries/
    CHK-07 the standard passes its own controls: an export built from the standard gets no FAIL
    CHK-08 the checker gives exactly the statuses in data/expected-results.json on the sample data
    CHK-09 the exception policy is complete and the sample register has every required column
    CHK-10 the label test cases are well formed and give the results the files expect
    CHK-11 every path in the README exists
    CHK-12 no text file in the folder contains a long dash
Exit code 1 when any check fails. Standard library only.
"""
import csv
import datetime as dt
import json
import os
import re
import sys

import check_labels as cb
import label_tests as lt
import make_sample_data as msd

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ISO = re.compile(r"^A\.\d{1,2}\.\d{1,2}$")
SOC2 = re.compile(r"^(CC|C)\d\.\d$")
HIPAA = re.compile(r"^164\.\d{3}\(\w\)(\(\d\))?$")
FIELDS = ["id", "area", "title", "severity", "check", "expected", "why", "frameworks", "fix", "apply",
          "effortDays", "rollout", "owner", "queries"]
ACTIONS = {"create", "edit_unlabelled", "scan", "downgrade", "attach_email", "share"}
AS_OF = dt.date(2026, 12, 14)


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def main(path):
    std = json.load(open(path, encoding="utf-8"))
    controls = std["controls"]
    export = json.loads(read("data", "labels-export.sample.json"))
    collector, publisher = read("scripts", "export-label-config.ps1"), read("scripts", "publish-labels.ps1")
    results = []

    def add(code, target, bad, detail_ok):
        results.append((code, target, "FAIL" if bad else "PASS", "; ".join(bad[:3]) + (f" (+{len(bad) - 3} more)" if len(bad) > 3 else "") if bad else detail_ok))

    bad = []
    for c in controls:
        miss = [f for f in FIELDS if f not in c]
        if miss:
            bad.append(f"{c.get('id', '?')} lacks {','.join(miss)}")
            continue
        if c["area"] not in std["areas"] or c["severity"] not in std["scoring"]["severityWeight"]:
            bad.append(f"{c['id']} area or severity unknown")
        if c["apply"] not in ("standard", "tenant", "manual") or c["rollout"] not in ("safe", "staged"):
            bad.append(f"{c['id']} apply or rollout value unknown")
        if c["check"] not in cb.CHECKS:
            bad.append(f"{c['id']} check {c['check']} does not exist")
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
    used = {c["check"] for c in controls}
    bad += [f"check {n} has no control" for n in sorted(set(cb.CHECKS) - used)]
    add("CHK-02", f"{len(std['areas'])} areas", bad, "IDs unique and every check is used")

    tax = std["taxonomy"]
    names = [l["name"] for l in tax]
    prios = [l["priority"] for l in tax]
    by = {l["name"]: l for l in tax}
    bad = [f"duplicate label {n}" for n in set(names) if names.count(n) > 1]
    bad += ["priorities are not unique"] if len(set(prios)) != len(prios) else []
    bad += [f"{l['name']} parent {l['parent']} missing" for l in tax if l["parent"] and l["parent"] not in by]
    bad += [f"{l['name']} tier {l['tier']} unknown" for l in tax if str(l["tier"]) not in std["tiers"]]
    bad += ["exactly one label must be the default"] if sum(1 for l in tax if l.get("default")) != 1 else []
    for p in std["publishing"]["policies"]:
        if p["labels"] != "all":
            bad += [f"{p['name']} lists unknown label {n}" for n in p["labels"] if n not in by]
        if p["defaultLabel"] not in by:
            bad.append(f"{p['name']} default label unknown")
    bad += [] if std["publishing"]["allStaffPolicy"] in {p["name"] for p in std["publishing"]["policies"]} else ["allStaffPolicy unknown"]
    sit_ids = {s["id"] for s in std["sensitiveInfoTypes"]}
    sit_names = {s["name"] for s in std["sensitiveInfoTypes"]}
    for a in std["autoLabeling"]:
        if a["sit"] not in sit_ids or a["label"] not in by:
            bad.append(f"{a['id']} refers to an unknown type or label")
        if a["label"] in by and any(l["parent"] == a["label"] for l in tax):
            bad.append(f"{a['id']} applies a parent label")
    bad += [f"required type {n} unknown" for n in std["requiredSensitiveInfoTypes"] if n not in sit_names]
    for n in std["sharingRules"]["externalNamedDomainLabels"]:
        if n not in by:
            bad.append(f"sharing rule label {n} unknown")
    add("CHK-03", f"{len(tax)} labels, {len(std['publishing']['policies'])} policies", bad, "taxonomy, policies and rules agree")

    leaf_names = set()

    def walk(value):
        if isinstance(value, dict):
            for k, v in value.items():
                leaf_names.add(k)
                walk(v)
        elif isinstance(value, list):
            for v in value:
                walk(v)

    walk({k: v for k, v in export.items() if k != "tenant"})
    leaf_names -= {"name", "id"}
    bad = [f"{k} not in collector" for k in sorted(leaf_names) if k not in collector]
    add("CHK-04", "collector and sample", bad, "every exported property is collected")

    bad = []
    for c in controls:
        quoted = f"'{c['id']}'" in publisher
        if c["apply"] == "tenant" and not quoted:
            bad.append(f"{c['id']} marked tenant but not in publish-labels.ps1")
        if c["apply"] != "tenant" and quoted:
            bad.append(f"{c['id']} is in publish-labels.ps1 but marked {c['apply']}")
    for needle in ("taxonomy", "publishing", "autoLabeling"):
        if needle not in publisher:
            bad.append(f"publish-labels.ps1 does not read {needle}")
    n_tenant = sum(c["apply"] == "tenant" for c in controls)
    add("CHK-05", "publish-labels.ps1", bad, f"{n_tenant} tenant, {sum(c['apply'] == 'standard' for c in controls)} from the standard, {sum(c['apply'] == 'manual' for c in controls)} manual")

    files = os.listdir(os.path.join(ROOT, "queries"))
    qnames = {q for c in controls for q in c["queries"]}
    bad = [f"{q} missing" for q in sorted(qnames) if not any(f.startswith(q + "-") for f in files)]
    add("CHK-06", f"{len(qnames)} query ids", bad, "all named queries exist")

    findings, _ = cb.run(std, msd.ideal_export(std), [], AS_OF)
    bad = [f"{f['id']} {f['status']}: {f['evidence']}" for f in findings if f["status"] != "PASS"]
    add("CHK-07", "design self-check", bad, f"the standard passes all {len(findings)} of its own controls")

    rows = cb.load_exceptions(os.path.join(ROOT, "data", "exception-register.sample.csv"))
    findings, _ = cb.run(std, export, rows, AS_OF)
    expected = json.loads(read("data", "expected-results.json"))
    got = {f["id"]: f["status"] for f in findings}
    bad = [f"{k} {got.get(k)} != {v}" for k, v in expected.items() if got.get(k) != v]
    bad += [f"{k} not in expected file" for k in got if k not in expected]
    add("CHK-08", "sample results", bad, f"{len(got)} statuses match the expected file")

    pol = std["exceptionPolicy"]
    with open(os.path.join(ROOT, "data", "exception-register.sample.csv"), newline="", encoding="utf-8") as fh:
        cols = csv.DictReader(fh).fieldnames
    bad = [f"register lacks {f}" for f in pol["requiredFields"] if f not in cols]
    bad += ["policy needs maxDays and warnDays"] if not (pol.get("maxDays") and pol.get("warnDays")) else []
    add("CHK-09", "exception policy", bad, f"{len(pol['requiredFields'])} required fields, max {pol['maxDays']} days")

    cases = json.loads(read("data", "label-test-cases.sample.json"))["cases"]
    cids = [c["id"] for c in cases]
    bad = [f"duplicate case {i}" for i in set(cids) if cids.count(i) > 1]
    for c in cases:
        if c["action"] not in ACTIONS:
            bad.append(f"{c['id']} action {c['action']}")
        for k in ("label", "from", "to", "existingLabel", "emailLabel"):
            if c.get(k) and c[k] not in by:
                bad.append(f"{c['id']} unknown label {c[k]}")
        for a in c.get("attachments", []):
            if a not in by:
                bad.append(f"{c['id']} unknown attachment label {a}")
        if not c.get("steps") or not c.get("expect"):
            bad.append(f"{c['id']} lacks steps or expect")
    if not bad:
        res = lt.run(std, cases)
        bad = [f"{r['id']} {r['status']}: {r['detail']}" for r in res if r["status"] in ("FAIL", "GAP CLOSED")]
        ok = f"{sum(r['status'] == 'PASS' for r in res)} pass, {sum(r['status'] == 'KNOWN GAP' for r in res)} known gap"
    else:
        ok = ""
    add("CHK-10", f"{len(cases)} test cases", bad, ok)

    readme = os.path.join(ROOT, "README.md")
    bad = []
    if os.path.exists(readme):
        text = read("README.md")
        for p in sorted(set(re.findall(r"`((?:runbooks|templates|docs|queries|scripts|config|data)/[A-Za-z0-9_./-]+)`", text))):
            if p.endswith("/") or "." not in p.rsplit("/", 1)[-1]:
                continue  # a folder or a shorthand such as queries/Q-01
            if not os.path.exists(os.path.join(ROOT, p)):
                bad.append(f"{p} missing")
    add("CHK-11", "README paths", bad, "every path in the README exists")

    bad = []
    for base, _, fs in os.walk(ROOT):
        if "__pycache__" in base:
            continue
        for f in fs:
            if f.endswith((".md", ".json", ".py", ".ps1", ".kql", ".csv", ".sh", ".svg")):
                with open(os.path.join(base, f), encoding="utf-8") as fh:
                    body = fh.read()
                if "\u2014" in body or "\u2013" in body:
                    bad.append(os.path.relpath(os.path.join(base, f), ROOT))
    add("CHK-12", "long dashes", bad, "none found")

    print(cb.table([list(r) for r in results], ["CHECK", "TARGET", "RESULT", "DETAIL"]))
    failed = sum(1 for r in results if r[2] == "FAIL")
    print(f"\n{len(results) - failed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
