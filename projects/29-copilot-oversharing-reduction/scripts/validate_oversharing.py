#!/usr/bin/env python3
"""Check that the oversharing kit agrees with itself.

Usage, from the project folder:
    validate_oversharing.py

Checks:
    CHK-01 the standard has every section, unique action and wave ids, and numbers where numbers belong
    CHK-02 the inventory has its columns, unique sites, and sensible counts
    CHK-03 scores stay inside the cap, tiers follow the thresholds, and more exposure never lowers a score
    CHK-04 the fixes never raise a score, and every site in a fixed tier ends Low
    CHK-05 every probe is well formed and agrees with the inventory (personas, sites, link and guest counts)
    CHK-06 probe results match data/expected-results.json, and no known gap is closed or missing
    CHK-07 the label layer and the hide layer each change at least one probe result when taken away
    CHK-08 the gate says HOLD now, HOLD in the interim state and GO after the fixes
    CHK-09 the plan covers every site once, W0 follows the standard, and fixes lower the score
    CHK-10 the sample files, the plan and the lab sheet match the generators
    CHK-11 the PowerShell scripts have a preview switch, the documented cmdlets and balanced braces
    CHK-12 the queries have a header, a table and balanced brackets
    CHK-13 every file named in the README exists
    CHK-14 no text file in the folder contains a long dash, a real-looking address or a client name
Exit code 1 when any check fails. Standard library only.
"""
import copy
import csv
import io
import json
import os
import re
import subprocess
import sys

import assess_exposure as ae
import cleanup_plan as cp
import exposure as ex
import make_sample_data as msd
import probe_runner as pr

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
RESULTS = []


def rel(*p):
    return os.path.join(ROOT, *p)


def check(cid, target, fn):
    try:
        detail = fn()
        RESULTS.append((cid, target, "PASS", detail or ""))
    except AssertionError as e:
        RESULTS.append((cid, target, "FAIL", str(e)))
    except Exception as e:  # a crash is a failure with a reason
        RESULTS.append((cid, target, "FAIL", "%s: %s" % (type(e).__name__, e)))


STD = ex.load_standard(rel("config", "oversharing-standard.json"))
ROWS = ex.load_inventory(rel("data", "site-inventory.sample.csv"))
with open(rel("data", "probe-cases.sample.json"), encoding="utf-8") as _fh:
    PROBES = json.load(_fh)


def chk01():
    for key in ["exposure", "labels", "actions", "interim", "fix", "waves", "gate"]:
        assert key in STD, "missing section " + key
    ids = [a["id"] for a in STD["actions"]]
    assert len(ids) == len(set(ids)) and ids == ["A%d" % i for i in range(1, 9)], "action ids"
    wids = [w["id"] for w in STD["waves"]]
    assert len(wids) == len(set(wids)), "wave ids repeat"
    for w in STD["waves"]:
        assert set(w["tiers"]) <= set(ex.TIERS), "wave %s names an unknown tier" % w["id"]
    for t in STD["fix"]["tiers"] + STD["interim"]["tiers"]:
        assert t in ex.TIERS, "unknown tier " + t
    th = STD["exposure"]["tiers"]
    assert th["Critical"] > th["High"] > th["Medium"] > 0, "tier thresholds must fall"
    assert set(STD["labels"]["copilotExcluded"]) <= {STD["labels"]["forHighSensitivity"], "Highly Confidential"}, "excluded labels"
    return "%d actions, %d waves" % (len(ids), len(wids))


def chk02():
    assert len(ROWS) == len({r["site_url"] for r in ROWS}), "duplicate site"
    for r in ROWS:
        assert r["sensitive_items"] <= r["items"], r["site_name"] + ": more sensitive items than items"
        assert r["workload"] in ("SharePoint", "OneDrive", "Teams"), r["site_name"] + ": workload"
        assert r["rcd"] in (0, 1) and r["everyone_except_external"] in (0, 1), r["site_name"] + ": flags"
        assert r["site_url"].startswith("https://contoso"), r["site_name"] + ": not a placeholder address"
    return "%d sites" % len(ROWS)


def chk03():
    cap = STD["exposure"]["cap"]
    base = {r["site_url"]: ex.score_site(STD, r) for r in ROWS}
    for r in ROWS:
        s = base[r["site_url"]]
        assert 0 <= s["score"] <= cap, r["site_name"] + ": score out of range"
        assert s["tier"] == ex.tier_for(STD, s["score"]), r["site_name"] + ": tier"
        if r["label"] in STD["exposure"]["openLabels"]:
            assert s["audience"] == 0, r["site_name"] + ": open on purpose but scored"
        more = dict(r)
        more["anyone_links"] += 5
        more["guests"] += 5
        assert ex.score_site(STD, more)["score"] >= s["score"], r["site_name"] + ": more exposure lowered the score"
    return "scores 0 to %.1f" % max(s["score"] for s in base.values())


def chk04():
    for r in ROWS:
        before = ex.score_site(STD, r)
        after = ex.score_site(STD, ex.apply_fix(STD, r))
        assert after["score"] <= before["score"], r["site_name"] + ": fix raised the score"
    for r in ex.fixed_inventory(STD, ROWS):
        assert ex.score_site(STD, r)["tier"] == "Low", r["site_name"] + " is not Low after the fixes"
    return "every site is Low after the fixes"


def chk05():
    by_url = {r["site_url"]: r for r in ROWS}
    for c in PROBES["cases"]:
        assert c["persona"] in PROBES["personas"], c["id"] + ": persona"
        assert c["intent"] in ("surface", "not_surface"), c["id"] + ": intent"
        it = c["item"]
        assert it["site"] in by_url, c["id"] + ": site is not in the inventory"
        site = by_url[it["site"]]
        for tok in it["audience"]:
            if tok == "Everyone":
                assert site["everyone_except_external"] == 1, c["id"] + ": Everyone but the site is not open to it"
            if tok == "AnyoneLink":
                assert site["anyone_links"] > 0, c["id"] + ": AnyoneLink but the site has none"
            if tok == "CompanyLink":
                assert site["org_wide_links"] > 0, c["id"] + ": CompanyLink but the site has none"
            if tok == "GuestInvited":
                assert site["guests"] > 0, c["id"] + ": GuestInvited but the site has no guests"
        assert it["sensitivity"] in ("none", "normal", "high"), c["id"] + ": sensitivity"
        if "knownGap" in c:
            assert {"kind", "owner", "workaround"} <= set(c["knownGap"]), c["id"] + ": known gap fields"
            assert c["knownGap"]["kind"] in ("leak", "miss"), c["id"] + ": gap kind"
        for p in it.get("recentlyOpenedBy", []):
            assert p in PROBES["personas"], c["id"] + ": recentlyOpenedBy"
    ids = [c["id"] for c in PROBES["cases"]]
    assert len(ids) == len(set(ids)), "probe ids repeat"
    return "%d probes, %d personas" % (len(ids), len(PROBES["personas"]))


def chk06():
    res = pr.run(STD, ROWS, PROBES)
    with open(rel("data", "expected-results.json"), encoding="utf-8") as fh:
        exp = json.load(fh)
    got = {r["id"]: {s: r["states"][s]["status"] for s in pr.STATES} for r in res}
    assert got == exp["probes"], "probe results differ from data/expected-results.json"
    bad = pr.failures(res)
    assert not bad, "unexpected after-state results: %s" % bad
    gaps = [r["id"] for r in res if r["gapKind"]]
    assert gaps, "no known gaps: a clean result needs a second look"
    s = pr.summary(res)
    return "now %s, after %s" % (s["now"], s["after"])


def chk07():
    base = {r["id"]: r["states"] for r in pr.run(STD, ROWS, PROBES)}
    no_label = copy.deepcopy(STD)
    no_label["labels"]["copilotExcluded"] = []
    changed = [r["id"] for r in pr.run(no_label, ROWS, PROBES) if r["states"] != base[r["id"]]]
    assert changed, "taking the label layer away changes no probe"
    no_hide = copy.deepcopy(STD)
    no_hide["interim"]["tiers"] = []
    changed2 = [r["id"] for r in pr.run(no_hide, ROWS, PROBES) if r["states"] != base[r["id"]]]
    assert changed2, "taking the hide layer away changes no probe"
    return "label layer: %s. hide layer: %d probes" % (", ".join(changed), len(changed2))


def chk08():
    out = []
    for state, want in [("now", "HOLD"), ("interim", "HOLD"), ("after", "GO")]:
        ranked = ae.build(STD, ROWS, state)
        leaks = pr.leaks(pr.run(STD, ROWS, PROBES), state)
        verdict, _ = ae.gate(STD, ranked, leaks)
        assert verdict == want, "%s: gate says %s, expected %s" % (state, verdict, want)
        out.append(verdict)
    return ", ".join(out)


def chk09():
    items = cp.build_plan(STD, ROWS)
    fix = [i for i in items if i["wave"] in ("W1", "W2", "W3", "Monitor")]
    seen = [i["url"] for i in fix]
    assert sorted(seen) == sorted(r["site_url"] for r in ROWS), "every site must be in exactly one fix or monitor row"
    w0 = {i["url"] for i in items if i["wave"] == "W0"}
    want = {r["site_url"] for r in ROWS if ex.score_site(STD, r)["tier"] in STD["interim"]["tiers"]}
    assert w0 == want, "W0 does not follow the standard"
    for i in items:
        if i["wave"] in ("W1", "W2", "W3") and i["actions"]:
            assert i["after"] < i["score"], i["site"] + ": the fix does not lower the score"
            assert i["effort"] > 0, i["site"] + ": no effort"
    return "%d rows" % len(items)


def chk10():
    assert msd.main.__name__ == "main"
    for rel_path, fn in msd.FILES.items():
        text = fn()
        with open(rel(rel_path), encoding="utf-8") as fh:
            assert fh.read() == text, rel_path + " differs from the generator"
    items = cp.build_plan(STD, ROWS)
    order = [w["id"] for w in STD["waves"]]
    items.sort(key=lambda i: (order.index(i["wave"]), -i["score"], i["site"]))
    here = os.path.dirname(os.path.abspath(__file__))
    tmp = rel("templates", ".plan-check.md")
    try:
        subprocess.run([sys.executable, os.path.join(here, "cleanup_plan.py"), rel("config", "oversharing-standard.json"),
                        rel("data", "site-inventory.sample.csv"), "--markdown", tmp], check=True, capture_output=True)
        subprocess.run([sys.executable, os.path.join(here, "probe_runner.py"), rel("config", "oversharing-standard.json"),
                        rel("data", "site-inventory.sample.csv"), rel("data", "probe-cases.sample.json"),
                        "--sheet", tmp + ".sheet"], capture_output=True)
        for stored, fresh in [("cleanup-plan.sample.md", tmp), ("lab-test-sheet.md", tmp + ".sheet")]:
            with open(rel("templates", stored), encoding="utf-8") as a, open(fresh, encoding="utf-8") as b:
                assert a.read() == b.read(), "templates/" + stored + " differs from the generator"
    finally:
        for f in (tmp, tmp + ".sheet"):
            if os.path.exists(f):
                os.remove(f)
    return "3 data files, plan and lab sheet"


def chk11():
    for name, must in [("collect-oversharing-data.ps1", ["Get-SPOSite", "Start-SPODataAccessGovernanceInsight", "-StartReports", "Set-StrictMode"]),
                       ("apply-interim-controls.ps1", ["Set-SPOSite", "RestrictContentOrgWideSearch", "[switch]$Apply", "[switch]$Remove", "SupportsShouldProcess", "Set-StrictMode"])]:
        with open(rel("scripts", name), encoding="utf-8") as fh:
            text = fh.read()
        for m in must:
            assert m in text, "%s lacks %s" % (name, m)
        code = re.sub(r"<#.*?#>", "", text, flags=re.S)
        code = re.sub(r"'[^']*'", "''", code)
        assert code.count("{") == code.count("}"), name + ": braces do not balance"
        assert code.count("(") == code.count(")"), name + ": parentheses do not balance"
        assert not re.search(r"[^\x00-\x7f]", text), name + ": non-ASCII character"
    with open(rel("scripts", "collect-oversharing-data.ps1"), encoding="utf-8") as fh:
        t = fh.read()
    assert not re.search(r"\b(Set|Remove|New|Add)-(SPO|PnP)", t), "the collector must stay read-only"
    for col in ex.COLUMNS:
        assert col in t, "the collector does not write column " + col
    return "2 scripts, static checks only (no PowerShell here)"


def chk12():
    n = 0
    for f in sorted(os.listdir(rel("queries"))):
        with open(rel("queries", f), encoding="utf-8") as fh:
            text = fh.read()
        assert text.startswith("// Q-"), f + ": no header"
        assert "Not run against a workspace" in text, f + ": must say it was not run"
        assert re.search(r"^(CopilotActivity|OfficeActivity|let )", text, re.M), f + ": no table"
        for a, b in ["()", "[]"]:
            assert text.count(a) == text.count(b), f + ": unbalanced " + a + b
        n += 1
    assert n == 4, "expected 4 queries"
    return "%d queries" % n


def chk13():
    with open(rel("README.md"), encoding="utf-8") as fh:
        text = fh.read()
    missing = []
    for m in set(re.findall(r"`((?:config|data|scripts|queries|runbooks|templates|docs|images)/[A-Za-z0-9_.\-]+)`", text)):
        folder, _, stem = m.partition("/")
        # A short name such as queries/Q-01 stands for the file that starts with it.
        if not os.path.exists(rel(m)) and not any(f.startswith(stem) for f in os.listdir(rel(folder))):
            missing.append(m)
    for m in set(re.findall(r"\]\(((?:images|runbooks|docs|templates)/[^)\s]+)\)", text)):
        if not os.path.exists(rel(m)):
            missing.append(m)
    assert not missing, "missing: " + ", ".join(sorted(missing))
    return "every file exists"


def chk14():
    dash = re.compile("[\u2013\u2014\u2015\u2212]")
    ip = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
    mail = re.compile(r"[\w.+-]+@(?!contoso)[\w-]+\.[\w.]+")
    bad = []
    for base, _, files in os.walk(ROOT):
        if "__pycache__" in base:
            continue
        for f in files:
            if f.endswith((".pyc",)):
                continue
            path = os.path.join(base, f)
            with open(path, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
            name = os.path.relpath(path, ROOT)
            if dash.search(text):
                bad.append(name + ": long dash")
            if ip.search(text):
                bad.append(name + ": address")
            if mail.search(text):
                bad.append(name + ": email")
            if re.search("crush" + "bank", text, re.I):
                bad.append(name + ": client name")
            for g in re.findall(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", text, re.I):
                if set(g.replace("-", "")) != {"0"}:
                    bad.append(name + ": guid " + g)
    assert not bad, "; ".join(bad)
    return "none found"


def main():
    for cid, target, fn in [("CHK-01", "standard", chk01), ("CHK-02", "inventory", chk02), ("CHK-03", "scoring", chk03),
                            ("CHK-04", "fixes", chk04), ("CHK-05", "probe files", chk05), ("CHK-06", "probe results", chk06),
                            ("CHK-07", "layers", chk07), ("CHK-08", "gate", chk08), ("CHK-09", "plan", chk09),
                            ("CHK-10", "sample files", chk10), ("CHK-11", "PowerShell scripts", chk11),
                            ("CHK-12", "queries", chk12), ("CHK-13", "file names in the guides", chk13),
                            ("CHK-14", "long dashes, addresses, names", chk14)]:
        check(cid, target, fn)
    print("CHECK   TARGET                        RESULT  DETAIL")
    print("------  ----------------------------  ------  " + "-" * 56)
    for cid, target, res, detail in RESULTS:
        print("%-6s  %-28s  %-6s  %s" % (cid, target, res, detail))
    failed = sum(1 for r in RESULTS if r[2] == "FAIL")
    print("\n%d passed, %d failed" % (len(RESULTS) - failed, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
