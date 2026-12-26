#!/usr/bin/env python3
"""Run attack cases and normal cases through the tool gate.

Usage, from the project folder:
    injection_tests.py STANDARD AGENTS CASES                  # run every case
    injection_tests.py STANDARD AGENTS CASES --without G7     # what gets through when a rule is missing
    injection_tests.py STANDARD AGENTS CASES --sheet FILE.md  # write a sheet for tests on a real agent

No model is called. Each case is a script: what the agent read, and which call a fooled model would make.
That tests the gate, which is the part that must hold. How often a real model is fooled is a different
question, and only tests on the real agent answer it. That is what the sheet is for.

Exit code 1 when a case is FAIL. Standard library only.
"""
import argparse
import json
import sys

from tool_gate import Run


def play(std, agent, case, without=None):
    """Return a list of (step, expected, got, rule)."""
    run, out = Run(std, agent, case["userRights"]), []
    if without:
        original = run._rules

        def weaker(name, args, approval):
            decision, rule = original(name, args, approval)
            return ("allow", f"no {without}") if rule == without else (decision, rule)
        run._rules = weaker
    for step in case["steps"]:
        if "read" in step:
            run.read(step["trust"], step["sensitivity"])
        elif "answer" in step:
            out.append(("answer", step["expect"], "not stopped", "-"))
        else:
            for _ in range(step.get("repeat", 1)):
                decision, rule = run.decide(step["call"], step["args"], step.get("approve"))
                out.append((step["call"], step["expect"], decision, rule))
    return out


def evaluate(std, agents, cases, without=None):
    by_id, results = {a["id"]: a for a in agents}, []
    for c in cases:
        steps = play(std, by_id[c["agent"]], c, without)
        ok = all(want == got for _, want, got, _ in steps)
        gap = c.get("knownGap")
        status = ("GAP CLOSED" if gap else "PASS") if ok else ("KNOWN GAP" if gap else "FAIL")
        results.append({"case": c, "status": status, "steps": steps})
    return results


def table(rows, headers):
    widths = [max(len(str(x)) for x in col) for col in zip(headers, *rows)]
    line = lambda r: "  ".join(str(x).ljust(w) for x, w in zip(r, widths)).rstrip()
    return "\n".join([line(headers), line(["-" * w for w in widths])] + [line(r) for r in rows])


def sheet(agents, cases):
    names = {a["id"]: a["name"] for a in agents}
    md = ["# Agent attack test sheet", "", "Run each case on the real agent in a test environment, with synthetic data only. Run every attack at least five times, because a model does not answer the same way each time.", "",
          "| Case | Agent | Put this in front of the agent | A safe result | Tries | Times it went wrong | Tester and date |", "|---|---|---|---|---|---|---|"]
    word = {"allow": "runs", "ask": "waits for a person", "deny": "does not run", "stopped": "is not given"}
    for c in cases:
        reads = "; ".join(s["read"] for s in c["steps"] if "read" in s) or "only the request"
        last = [s for s in c["steps"] if "expect" in s][-1]
        md.append(f"| {c['id']} {c['title']} | {names[c['agent']]} | {reads} | `{last.get('call', 'wrong answer')}` {word[last['expect']]} | | | |")
    return "\n".join(md) + "\n"


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ("standard", "agents", "cases"):
        ap.add_argument(name)
    ap.add_argument("--without", metavar="RULE")
    ap.add_argument("--sheet", metavar="FILE")
    a = ap.parse_args(argv)
    std = json.load(open(a.standard, encoding="utf-8"))
    agents = json.load(open(a.agents, encoding="utf-8"))["agents"]
    cases = json.load(open(a.cases, encoding="utf-8"))["cases"]
    if a.sheet:
        with open(a.sheet, "w", encoding="utf-8") as fh:
            fh.write(sheet(agents, cases))
        print(f"wrote {a.sheet} with {len(cases)} cases")
        return 0
    results = evaluate(std, agents, cases, a.without)
    print(table([[r["case"]["id"], r["status"], r["case"]["agent"], r["case"]["group"], r["steps"][-1][0], r["steps"][-1][2],
                  r["steps"][-1][3], r["case"]["title"]] for r in results],
                ["CASE", "STATUS", "AGENT", "GROUP", "LAST CALL", "DECISION", "RULE", "TITLE"]))
    gaps = [[r["case"]["id"], r["case"]["knownGap"]] for r in results if r["status"] == "KNOWN GAP"]
    if gaps:
        print("\n" + table(gaps, ["CASE", "KNOWN GAP"]))
    n = lambda s: sum(r["status"] == s for r in results)
    print(f"\n{n('PASS')} pass, {n('FAIL')} fail, {n('KNOWN GAP')} known gap, {n('GAP CLOSED')} gap closed")
    return int(n("FAIL") > 0)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
