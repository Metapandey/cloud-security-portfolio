#!/usr/bin/env python3
"""Check that the DLP kit agrees with itself.

Usage, from the project folder:
    validate_dlp.py STANDARD

Checks:
    CHK-01 every control has the fields, a known area, severity, apply value, framework references and a check function
    CHK-02 control IDs are unique and match their area prefix, and every check function belongs to a control
    CHK-03 the sensitive information types, DLP policies, rules and retention settings agree with each other
    CHK-04 the collector reads every setting that the sample export holds
    CHK-05 controls applied at tenant level are in publish-dlp.ps1, and manual ones are not
    CHK-06 every query named in a control exists in queries/, and every content search has a header
    CHK-07 the standard passes its own controls: an export built from the standard gets no FAIL
    CHK-08 the checker gives exactly the statuses in data/expected-results.json on the sample data
    CHK-09 the exception policy is complete and the sample register has every required column
    CHK-10 the DLP test cases are well formed and give the results the files expect
    CHK-11 the sharing inventory has its columns and the report ranks it with scores inside the cap
    CHK-12 every path in the README exists
    CHK-13 no text file in the folder contains a long dash
Exit code 1 when any check fails. Standard library only.
"""
import csv
import datetime as dt
import json
import os
import re
import sys

import check_dlp as cd
import dlp_tests as dt_
import make_sample_data as msd
import oversharing_report as osr

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ISO = re.compile(r"^A\.\d{1,2}\.\d{1,2}$")
SOC2 = re.compile(r"^(CC|C)\d\.\d$")
HIPAA = re.compile(r"^164\.\d{3}\(\w\)(\(\d\))?$")
FIELDS = ["id", "area", "title", "severity", "check", "expected", "why", "frameworks", "fix", "apply",
          "effortDays", "rollout", "owner", "queries"]
ACTIONS = {"send_email", "share_file", "teams_message", "onedrive_file"}
MODES = {"Enable", "TestWithNotifications", "TestWithoutNotifications"}
RULE_ACTIONS = {"audit", "tip", "block_override", "block"}
LOCATIONS = {"Exchange", "SharePoint", "OneDrive", "Teams"}
RET_LOCATIONS = {"Exchange", "SharePoint", "OneDrive", "TeamsChat", "TeamsChannel"}
RET_ACTIONS = {"Keep", "Delete", "KeepAndDelete"}
INVENTORY_COLUMNS = ["site_url", "site_name", "primary_owner", "items", "sensitive_items", "label", "anyone_links",
                     "company_links", "everyone_group", "guests", "last_activity_days"]
AS_OF = dt.date(2026, 12, 14)


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def main(path):
    std = json.load(open(path, encoding="utf-8"))
    controls = std["controls"]
    export = json.loads(read("data", "dlp-export.sample.json"))
    collector, publisher = read("scripts", "export-dlp-config.ps1"), read("scripts", "publish-dlp.ps1")
    results = []

    def add(code, target, bad, detail_ok):
        results.append((code, target, "FAIL" if bad else "PASS",
                        "; ".join(bad[:3]) + (f" (+{len(bad) - 3} more)" if len(bad) > 3 else "") if bad else detail_ok))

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
        if c["check"] not in cd.CHECKS:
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
    bad += [f"check {n} has no control" for n in sorted(set(cd.CHECKS) - used)]
    add("CHK-02", f"{len(std['areas'])} areas", bad, "IDs unique and every check is used")

    sits = {s["id"]: s for s in std["sensitiveInfoTypes"]}
    sit_names = {s["name"] for s in sits.values()}
    bad = [f"duplicate type {i}" for i in set(s["id"] for s in sits.values()) if [x["id"] for x in std["sensitiveInfoTypes"]].count(i) > 1]
    for s in sits.values():
        try:
            re.compile(s["pattern"])
        except re.error:
            bad.append(f"{s['id']} pattern does not compile")
        if not s["keywords"]:
            bad.append(f"{s['id']} has no supporting words")
    bad += [f"required type {n} unknown" for n in std["requiredSensitiveInfoTypes"] if n not in sit_names]
    bad += [f"mustBlockExternal {n} is not required" for n in std["mustBlockExternal"] if n not in std["requiredSensitiveInfoTypes"]]
    rule_ids, used_sits = [], set()
    for p in std["dlpPolicies"]:
        if p["mode"] not in MODES or not set(p["locations"]) <= LOCATIONS or not p["locations"]:
            bad.append(f"{p['name']} mode or locations")
        for r in p["rules"]:
            rule_ids.append(r["id"])
            if ("sit" in r) == ("label" in r):
                bad.append(f"{r['id']} needs exactly one of sit and label")
            if "sit" in r:
                used_sits.add(sits[r["sit"]]["name"] if r["sit"] in sits else r["sit"])
                if r["sit"] not in sits:
                    bad.append(f"{r['id']} unknown type {r['sit']}")
            if r["action"] not in RULE_ACTIONS or r["audience"] not in ("any", "internal", "external"):
                bad.append(f"{r['id']} action or audience")
            if r["action"] == "block_override" and not r.get("overrideRequiresJustification"):
                bad.append(f"{r['id']} override without justification")
            if r["action"] in ("block", "block_override") and not r.get("alert"):
                bad.append(f"{r['id']} blocks without an alert")
            if r.get("maxCount") and r["maxCount"] < r.get("minCount", 0):
                bad.append(f"{r['id']} maxCount below minCount")
    bad += [f"duplicate rule {i}" for i in set(rule_ids) if rule_ids.count(i) > 1]
    bad += [f"required type {n} has no rule" for n in std["requiredSensitiveInfoTypes"] if n not in used_sits]
    ret = std["retention"]
    for p in ret["policies"]:
        if p["action"] not in RET_ACTIONS or not set(p["locations"]) <= RET_LOCATIONS or p["durationDays"] <= 0:
            bad.append(f"{p['id']} action, locations or period")
    for l in ret["labels"]:
        if l["action"] not in RET_ACTIONS or l["durationDays"] <= 0:
            bad.append(f"{l['id']} action or period")
    ov = std["oversharing"]
    mins = [t["min"] for t in ov["tiers"]]
    if mins != sorted(mins, reverse=True) or mins[-1] != 0:
        bad.append("oversharing tiers must fall to 0")
    for k in ("anyoneLinks", "everyoneGroup", "companyLinks", "guests", "unlabelled", "noOwner", "stale"):
        if k not in ov["actions"]:
            bad.append(f"oversharing action {k} missing")
    add("CHK-03", f"{len(sits)} types, {len(std['dlpPolicies'])} policies, {len(rule_ids)} rules", bad,
        "types, policies, rules and retention agree")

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
    leaf_names -= {"name", "id", "type", "groups"}
    bad = [f"{k} not in collector" for k in sorted(leaf_names) if k not in collector]
    add("CHK-04", "collector and sample", bad, "every exported property is collected")

    bad = []
    for c in controls:
        quoted = f"'{c['id']}'" in publisher
        if c["apply"] == "tenant" and not quoted:
            bad.append(f"{c['id']} marked tenant but not in publish-dlp.ps1")
        if c["apply"] != "tenant" and quoted:
            bad.append(f"{c['id']} is in publish-dlp.ps1 but marked {c['apply']}")
    for needle in ("dlpPolicies", "retention", "sensitiveInfoTypes"):
        if needle not in publisher:
            bad.append(f"publish-dlp.ps1 does not read {needle}")
    for p in std["dlpPolicies"]:
        if f"'{p['id']}'" not in publisher or p["name"] not in publisher:
            bad.append(f"{p['id']} is not named in publish-dlp.ps1")
    n_t = sum(c["apply"] == "tenant" for c in controls)
    add("CHK-05", "publish-dlp.ps1", bad,
        f"{n_t} tenant, {sum(c['apply'] == 'standard' for c in controls)} from the standard, {sum(c['apply'] == 'manual' for c in controls)} manual")

    files = os.listdir(os.path.join(ROOT, "queries"))
    qnames = {q for c in controls for q in c["queries"]}
    bad = [f"{q} missing" for q in sorted(qnames) if not any(f.startswith(q + "-") for f in files)]
    searches = sorted(os.listdir(os.path.join(ROOT, "searches")))
    for f in searches:
        if not read("searches", f).lstrip().startswith("//"):
            bad.append(f"searches/{f} has no header comment")
    add("CHK-06", f"{len(qnames)} query ids, {len(searches)} searches", bad, "all named queries exist and searches have headers")

    findings, _ = cd.run(std, msd.ideal_export(std), [], AS_OF)
    bad = [f"{f['id']} {f['status']}: {f['evidence']}" for f in findings if f["status"] != "PASS"]
    add("CHK-07", "design self-check", bad, f"the standard passes all {len(findings)} of its own controls")

    rows = cd.load_exceptions(os.path.join(ROOT, "data", "exception-register.sample.csv"))
    findings, _ = cd.run(std, export, rows, AS_OF)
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

    cases = json.loads(read("data", "dlp-test-cases.sample.json"))["cases"]
    cids = [c["id"] for c in cases]
    known_labels = {r["label"] for p in std["dlpPolicies"] for r in p["rules"] if "label" in r} | {"Confidential-AllEmployees"}
    bad = [f"duplicate case {i}" for i in set(cids) if cids.count(i) > 1]
    for c in cases:
        if c["action"] not in ACTIONS or c["audience"] not in ("internal", "external"):
            bad.append(f"{c['id']} action or audience")
        if c.get("label") and c["label"] not in known_labels:
            bad.append(f"{c['id']} unknown label {c['label']}")
        if c.get("mode") and c["mode"] not in MODES:
            bad.append(f"{c['id']} unknown mode")
        if not c.get("steps") or not c.get("expect") or "outcome" not in c["expect"]:
            bad.append(f"{c['id']} lacks steps or expect")
    if not bad:
        res = dt_.run(std, cases)
        bad = [f"{r['id']} {r['status']}: {r['detail']}" for r in res if r["status"] in ("FAIL", "GAP CLOSED")]
        ok = f"{sum(r['status'] == 'PASS' for r in res)} pass, {sum(r['status'] == 'KNOWN GAP' for r in res)} known gap"
    else:
        ok = ""
    add("CHK-10", f"{len(cases)} test cases", bad, ok)

    inv_path = os.path.join(ROOT, "data", "sharing-inventory.sample.csv")
    with open(inv_path, newline="", encoding="utf-8") as fh:
        cols = csv.DictReader(fh).fieldnames
    bad = [f"inventory lacks {c}" for c in INVENTORY_COLUMNS if c not in cols]
    if not bad:
        ranked = osr.analyse(std, osr.load_inventory(inv_path))
        cap = std["oversharing"]["cap"]
        bad += [f"{s['site_name']} score {s['score']} outside 0 to {cap}" for s in ranked if not 0 <= s["score"] <= cap]
        bad += [f"{s['site_name']} sensitive items exceed items" for s in ranked if s["sensitive_items"] > s["items"]]
        bad += ["ranking is not in score order"] if [s["score"] for s in ranked] != sorted((s["score"] for s in ranked), reverse=True) else []
        bad += ["the sample has no Critical site"] if not any(s["tier"] == "Critical" for s in ranked) else []
    add("CHK-11", "sharing inventory", bad, f"{len(osr.load_inventory(inv_path))} sites rank inside the cap")

    readme = os.path.join(ROOT, "README.md")
    bad = []
    if os.path.exists(readme):
        text = read("README.md")
        for p in sorted(set(re.findall(r"`((?:runbooks|templates|docs|queries|searches|scripts|config|data)/[A-Za-z0-9_./-]+)`", text))):
            if p.endswith("/") or "." not in p.rsplit("/", 1)[-1]:
                continue  # a folder or a shorthand such as queries/Q-01
            if not os.path.exists(os.path.join(ROOT, p)):
                bad.append(f"{p} missing")
    add("CHK-12", "README paths", bad, "every path in the README exists")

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
    add("CHK-13", "long dashes", bad, "none found")

    print(cd.table([list(r) for r in results], ["CHECK", "TARGET", "RESULT", "DETAIL"]))
    failed = sum(1 for r in results if r[2] == "FAIL")
    print(f"\n{len(results) - failed} passed, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
