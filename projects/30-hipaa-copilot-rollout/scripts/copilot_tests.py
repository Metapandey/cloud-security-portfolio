#!/usr/bin/env python3
"""Run the Copilot test cases against the standard, or write them as a sheet for a lab tenant.

Usage, from the project folder:
    copilot_tests.py STANDARD CASES                  # simulate every case and compare with the expectation
    copilot_tests.py STANDARD CASES --sheet FILE.md  # write a manual test sheet for a lab tenant

What this is: a model of the design in config/copilot-hipaa-standard.json. It answers one question: does the
design say what the privacy officer signed off? It does NOT call Microsoft 365 Copilot and does not prove
what a tenant does. Only the lab sheet, run by hand with synthetic files, shows that.

Order of the model: device rule, prompt rules, then each source (access, label rule, encryption rights,
outside mail), then web search. A type match with a supporting word within 300 characters has confidence
85, without one 65. The exit code is 1 when any case is FAIL. Standard library only.
"""
import argparse
import json
import re
import sys

PROXIMITY = 300


def confidence(std, text):
    """Return the highest confidence of any PHI type in the text, 0 when there is none."""
    best = 0
    for sit in std["sensitiveInfoTypes"]:
        for m in re.finditer(sit["pattern"], text, re.IGNORECASE):
            window = text[max(0, m.start() - PROXIMITY):m.end() + PROXIMITY].lower()
            words = any(re.search(r"\b" + re.escape(k) + r"\b", window) for k in sit["keywords"])
            best = max(best, 85 if words else 65)
    return best


def simulate(std, case):
    rules = {r["id"]: r for r in std["copilotRules"] if r["id"] not in case.get("rulesOff", [])}
    if case["device"] != "compliant":
        return {"outcome": "sign_in_blocked"}
    level = confidence(std, case["prompt"])

    def prompt_rule(action):
        return any(r["condition"] == "prompt_sit" and r["action"] == action and level >= r["minConfidence"] for r in rules.values())

    if level and prompt_rule("block_prompt"):
        return {"outcome": "prompt_blocked"}
    used = []
    for s in case["sources"]:
        if not s["canOpen"]:
            continue
        if any(r["condition"] == "label" and r["label"] == s["label"] for r in rules.values()):
            continue
        # The restricted label encrypts, so Copilot also needs the EXTRACT right.
        if s["label"] == std["label"]["name"] and not s["extract"]:
            continue
        if s["kind"] == "external_mail" and any(r["condition"] == "external_mail" for r in rules.values()):
            continue
        used.append(s["name"])
    web = case["webSetting"] == "Enabled" and not (level and prompt_rule("block_web"))
    return {"outcome": "answered", "used": used, "webSearch": web}


def judge(case, got):
    wrong = [f"{k} expected {v}, got {got.get(k)}" for k, v in case["expect"].items() if got.get(k) != v]
    gap = case.get("knownGap")
    if not wrong:
        return ("GAP CLOSED" if gap else "PASS"), ""
    return ("KNOWN GAP" if gap else "FAIL"), "; ".join(wrong)


def run(std, cases):
    out = []
    for c in cases:
        got = simulate(std, c)
        status, detail = judge(c, got)
        out.append({"id": c["id"], "title": c["title"], "status": status, "got": got, "detail": detail, "gap": c.get("knownGap", "")})
    return out


def table(rows, headers):
    widths = [max(len(str(x)) for x in col) for col in zip(headers, *rows)]
    line = lambda r: "  ".join(str(x).ljust(w) for x, w in zip(r, widths)).rstrip()
    return "\n".join([line(headers), line(["-" * w for w in widths])] + [line(r) for r in rows])


def sheet(cases):
    md = ["# Lab test sheet", "", "Run every case in a lab tenant with a test user and synthetic files. Write what happened.", "",
          "| Case | What to do | Device | Web search | Prompt | Expected | Result | Date and tester |", "|---|---|---|---|---|---|---|---|"]
    for c in cases:
        e = c["expect"]
        want = e["outcome"].replace("_", " ")
        if "used" in e:
            want += f", uses {', '.join(e['used']) or 'no protected or blocked source'}, web search {'on' if e['webSearch'] else 'off'}"
        if c.get("knownGap"):
            want += f". Known gap: {c['knownGap']}"
        md.append(f"| {c['id']} {c['title']} | {c['steps']} | {c['device']} | {c['webSetting']} | {c['prompt']} | {want} | | |")
    return "\n".join(md) + "\n"


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("standard")
    ap.add_argument("cases")
    ap.add_argument("--sheet")
    a = ap.parse_args(argv)
    std = json.load(open(a.standard, encoding="utf-8"))
    cases = json.load(open(a.cases, encoding="utf-8"))["cases"]
    if a.sheet:
        with open(a.sheet, "w", encoding="utf-8") as fh:
            fh.write(sheet(cases))
        print(f"wrote {a.sheet} with {len(cases)} cases")
        return 0
    res = run(std, cases)
    rows = []
    for r in res:
        g = r["got"]
        rows.append([r["id"], r["status"], g["outcome"], ", ".join(g.get("used", [])) or "-",
                     {True: "yes", False: "no"}.get(g.get("webSearch"), "-"), r["title"]])
    print(table(rows, ["CASE", "STATUS", "OUTCOME", "SOURCES USED", "WEB", "TITLE"]))
    notes = [[r["id"], r["detail"] or r["gap"]] for r in res if r["status"] != "PASS"]
    if notes:
        print("\n" + table(notes, ["CASE", "DETAIL"]))
    n = lambda s: sum(r["status"] == s for r in res)
    print(f"\n{n('PASS')} pass, {n('FAIL')} fail, {n('KNOWN GAP')} known gap, {n('GAP CLOSED')} gap closed")
    return int(n("FAIL") > 0)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
