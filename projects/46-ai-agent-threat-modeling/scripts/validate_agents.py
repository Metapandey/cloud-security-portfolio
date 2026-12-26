#!/usr/bin/env python3
"""Fail when the standard, the scripts, the sample data and the guides stop agreeing.

Usage: validate_agents.py    (from anywhere, no arguments)

Exit code 1 when a check fails. Standard library only.
"""
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import injection_tests as it  # noqa: E402
import threat_model as tm  # noqa: E402
import tool_gate as tg  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
STRIDE = {"Spoofing", "Tampering", "Repudiation", "Information disclosure", "Denial of service", "Elevation of privilege"}
EFFECTS = {"read", "write", "send", "delete", "pay", "execute", "reset_access"}


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def main():
    std = json.loads(read("config", "agent-standard.json"))
    agents = json.loads(read("data", "agents.sample.json"))["agents"]
    cases = json.loads(read("data", "attack-cases.sample.json"))["cases"]
    expected = json.loads(read("data", "expected-results.json"))
    threats, results = std["threats"], []

    def add(target, bad, ok):
        results.append([f"CHK-{len(results) + 1:02d}", target, "FAIL" if bad else "PASS", "; ".join(bad[:3]) if bad else ok])

    bad = []
    for t in threats:
        if not re.fullmatch(r"ASI(0[1-9]|10)", t["owasp"]) or t["stride"] not in STRIDE or t["nistAiRmf"] not in ("GOVERN", "MAP", "MEASURE", "MANAGE"):
            bad.append(f"{t['id']} reference")
        bad += [f"{t['id']} names unknown control {c}" for c in t["controls"] if c not in std["controls"]]
        if not any(t["controls"].values()):
            bad.append(f"{t['id']} has no control that lowers it")
    ids = [t["id"] for t in threats]
    bad += [f"duplicate {i}" for i in set(ids) if ids.count(i) > 1]
    bad += [f"control {c} is not used" for c in std["controls"] if not any(c in t["controls"] for t in threats)]
    add(f"{len(threats)} threats, {len(std['controls'])} controls", bad, "complete, and every control is used")

    bad = []
    for a in agents:
        bad += [f"{a['id']} unknown control {c}" for c in a["controls"] if c not in std["controls"]]
        bad += [f"{a['id']} tool {t['name']}" for t in a["tools"] if t["effect"] not in EFFECTS or t["reach"] not in ("internal", "external")]
        bad += [f"{a['id']} data {d['name']}" for d in a["data"] if d["sensitivity"] not in std["scale"]["sensitivity"]]
        bad += [f"{a['id']} claims an allow list and {t['name']} has none" for t in a["tools"]
                if t["reach"] == "external" and "allow_list" in a["controls"] and not t.get("allowed")]
    add(f"{len(agents)} agents", bad, "every tool, data class and control is known")

    models = {a["id"]: tm.assess(std, a) for a in agents}
    got = {k: {"decision": r["decision"], "worst": r["worst"], "leak": r["leak"]} for k, r in models.items()}
    bad = [f"{k} gave {got.get(k)}" for k in set(got) | set(expected) if got.get(k) != expected.get(k)]
    add("threat models", bad, "decisions match the expected file")

    # More controls must never make an agent look worse, and an agent with every control must not be blocked.
    bad = []
    for a in agents:
        full = tm.assess(std, {**a, "owner": "someone", "controls": list(std["controls"])})
        none = tm.assess(std, {**a, "controls": []})
        if full["decision"] == "BLOCK":
            bad.append(f"{a['id']} is blocked with every control")
        if none["worst"] < models[a["id"]]["worst"] or full["worst"] > models[a["id"]]["worst"]:
            bad.append(f"{a['id']} scores in the wrong direction")
    guarded = next(a for a in agents if models[a["id"]]["leak"] == "guarded")
    for c in ("tool_gate", "source_marking", "allow_list"):
        less = {**guarded, "controls": [x for x in guarded["controls"] if x != c]}
        if tm.assess(std, less)["decision"] != "BLOCK":
            bad.append(f"{guarded['id']} without {c} is not blocked")
    add("scoring", bad, "controls only help, and the leak path needs all three guards")

    res = it.evaluate(std, agents, cases)
    bad = [f"{r['case']['id']} {r['status']}" for r in res if r["status"] in ("FAIL", "GAP CLOSED")]
    add(f"{len(cases)} cases", bad, f"{sum(r['status'] == 'PASS' for r in res)} pass, {sum(r['status'] == 'KNOWN GAP' for r in res)} known gap")

    rules = re.findall(r"^    (G\d)  ", tg.__doc__, re.MULTILINE)
    bad = [f"no case notices that {g} is gone" for g in rules if not any(r["status"] == "FAIL" for r in it.evaluate(std, agents, cases, g))]
    add(f"{len(rules)} gate rules", bad, "a case fails for every rule that is taken away")

    # Tricks with addresses. None of them may count as an approved target.
    good = ["docs.contoso.example"]
    tricks = [{"url": u} for u in ("http://docs.contoso.example/", "https://docs.contoso.example@evil.example/", "https://docs.contoso.example.evil.example/",
                                   "https://evil.example/docs.contoso.example", "//docs.contoso.example", "https://[bad", "", None)]
    tricks += [{"to": t} for t in ("a@evil.example,b@docs.contoso.example", "a@docs.contoso.example@evil.example", "docs.contoso.example", "")] + [{}]
    bad = [str(t) for t in tricks if tg.target(t) in good]
    if tg.target({"url": "https://DOCS.contoso.example/a"}) not in good or tg.target({"to": "a@docs.contoso.example"}) not in good:
        bad.append("a correct address is refused")
    add(f"{len(tricks)} address tricks", bad, "none is taken for an approved address")

    files = [os.path.basename(f) for f in glob.glob(os.path.join(ROOT, "queries", "*.kql"))]
    named = {q for t in threats for q in t["queries"]}
    bad = [f"{q} is missing" for q in sorted(named) if not any(f.startswith(q) for f in files)] + [f"{f} is not used" for f in files if f[:4] not in named]
    add(f"{len(files)} queries", bad, "every query belongs to a threat")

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

    print(tm.table(results, ["CHECK", "TARGET", "RESULT", "DETAIL"]))
    failed = sum(r[2] == "FAIL" for r in results)
    print(f"\n{len(results) - failed} passed, {failed} failed")
    return int(failed > 0)


if __name__ == "__main__":
    sys.exit(main())
