#!/usr/bin/env python3
"""Build a threat model for each AI agent from a short description of the agent.

Usage, from the project folder:
    threat_model.py STANDARD AGENTS                       # one line per agent, then its open threats
    threat_model.py STANDARD AGENTS --agent AG-2          # one agent in detail
    threat_model.py STANDARD AGENTS --markdown FOLDER     # write one threat model document per agent
    threat_model.py STANDARD AGENTS --fail-on-block       # exit code 1 when an agent must not be released

Risk is likelihood (1 to 5) times impact (1 to 5). The facts of the agent raise both numbers, and the
controls it has lower the likelihood. The weights are judgement, not measurement, and they live in the
standard so that people can argue about them in one place.

Three facts together get their own check: private data, content from outside, and a way out. An agent with
all three can be talked into leaking data. It is BLOCKED unless it has a tool gate, source marking and an
allow list. Standard library only.
"""
import argparse
import json
import os
import sys


def facts(std, agent):
    order = std["scale"]["sensitivity"]
    top = max((order.index(d["sensitivity"]) for d in agent["data"]), default=0)
    return {
        "Sensitive": top >= order.index("confidential"),
        "Untrusted": any(i["trust"] == "untrusted" for i in agent["inputs"]),
        "Outlet": any(t["reach"] == "external" for t in agent["tools"]),
        "Power": any(t["effect"] in std["gate"]["powerEffects"] for t in agent["tools"]),
        "SharedIdentity": agent["identity"] != "end_user",
        "WideAudience": agent["audience"] == "everyone",
        "servers": bool(agent["servers"]),
        "memory": agent["memory"] == "persistent",
    }


def level(spec, known):
    value = spec["base"] + sum(v for k, v in spec.items() if k.startswith("add") and known[k[3:]])
    return max(1, min(5, value))


def assess(std, agent):
    known = facts(std, agent)
    have = set(agent["controls"])
    rows = []
    for t in std["threats"]:
        need = t["impact"].get("needs")
        if need and not known[need]:
            continue
        impact, before = level(t["impact"], known), level(t["likelihood"], known)
        after = max(1, before - sum(v for c, v in t["controls"].items() if c in have))
        rows.append({"id": t["id"], "title": t["title"], "owasp": t["owasp"], "stride": t["stride"], "nist": t["nistAiRmf"],
                     "story": t["story"], "before": before * impact, "after": after * impact,
                     "missing": [c for c in t["controls"] if c not in have]})
    leak = known["Sensitive"] and known["Untrusted"] and known["Outlet"]
    leak_open = leak and not {"tool_gate", "source_marking", "allow_list"} <= have
    worst = max(r["after"] for r in rows)
    limits = std["scale"]["release"]
    reasons = []
    if not agent["owner"].strip():
        reasons.append("no owner")
    if leak_open:
        reasons.append("private data, outside content and a way out, without all three guards")
    if worst >= limits["blockAt"]:
        reasons.append(f"a threat at {worst}")
    decision = "BLOCK" if reasons else "REVIEW" if worst >= limits["reviewAt"] else "RELEASE"
    if decision == "REVIEW":
        reasons.append(f"highest threat is {worst}")
    return {"agent": agent, "rows": sorted(rows, key=lambda r: (-r["after"], r["id"])), "decision": decision, "reasons": reasons,
            "worst": worst, "leak": "open" if leak_open else "guarded" if leak else "no"}


def table(rows, headers):
    widths = [max(len(str(x)) for x in col) for col in zip(headers, *rows)]
    line = lambda r: "  ".join(str(x).ljust(w) for x, w in zip(r, widths)).rstrip()
    return "\n".join([line(headers), line(["-" * w for w in widths])] + [line(r) for r in rows])


def markdown(std, res):
    a = res["agent"]
    md = [f"# Threat model: {a['name']} ({a['id']})", "", f"**Decision: {res['decision']}**" + (f" ({'; '.join(res['reasons'])})" if res["reasons"] else ""), "",
          a["purpose"] + ".", "", "| Fact | Value |", "|---|---|", f"| Owner | {a['owner'] or 'none'} |", f"| Acts as | {a['identity'].replace('_', ' ')} |",
          f"| Used by | {a['audience']} |", f"| Reads | {', '.join(i['name'] + ' (' + i['trust'] + ')' for i in a['inputs'])} |",
          f"| Data | {', '.join(d['name'] + ' (' + d['sensitivity'] + ')' for d in a['data'])} |",
          f"| Tools | {', '.join(t['name'] + ' (' + t['effect'].replace('_', ' ') + ', ' + t['reach'] + ')' for t in a['tools'])} |",
          f"| Memory | {a['memory']} |", f"| Private data, outside content and a way out | {res['leak']} |", "",
          "| Threat | OWASP | STRIDE | NIST AI RMF | Before | After | Missing controls |", "|---|---|---|---|---|---|---|"]
    md += [f"| {r['id']} {r['title']} | {r['owasp']} | {r['stride']} | {r['nist']} | {r['before']} | {r['after']} | {', '.join(c.replace('_', ' ') for c in r['missing']) or 'none'} |" for r in res["rows"]]
    md += ["", "## What the threats mean here", ""] + [f"- **{r['id']}:** {r['story']}" for r in res["rows"]]
    todo = list(dict.fromkeys(c for r in res["rows"] for c in r["missing"]))
    md += ["", "## Controls to add, most urgent first", ""] + ([f"{n}. {std['controls'][c]}" for n, c in enumerate(todo, 1)] or ["None."])
    return "\n".join(md) + "\n"


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("standard")
    ap.add_argument("agents")
    ap.add_argument("--agent")
    ap.add_argument("--markdown", metavar="FOLDER")
    ap.add_argument("--fail-on-block", action="store_true")
    a = ap.parse_args(argv)
    std = json.load(open(a.standard, encoding="utf-8"))
    agents = json.load(open(a.agents, encoding="utf-8"))["agents"]
    results = [assess(std, x) for x in agents if a.agent in (None, x["id"])]
    if not results:
        print(f"no agent {a.agent}")
        return 2
    print(table([[r["agent"]["id"], r["decision"], r["worst"], r["leak"], r["agent"]["name"], "; ".join(r["reasons"]) or "-"] for r in results],
                ["AGENT", "DECISION", "WORST", "LEAK PATH", "NAME", "WHY"]))
    floor = 0 if a.agent else std["scale"]["release"]["reviewAt"]
    rows = [[r["agent"]["id"], t["id"], t["owasp"], t["before"], t["after"], t["title"], ", ".join(t["missing"]) or "none"]
            for r in results for t in r["rows"] if t["after"] >= floor]
    if rows:
        print("\n" + table(rows, ["AGENT", "THREAT", "OWASP", "BEFORE", "AFTER", "TITLE", "MISSING CONTROLS"]))
    if a.markdown:
        os.makedirs(a.markdown, exist_ok=True)
        for r in results:
            with open(os.path.join(a.markdown, f"{r['agent']['id']}.md"), "w", encoding="utf-8") as fh:
                fh.write(markdown(std, r))
        print(f"\nwrote {len(results)} threat models to {a.markdown}")
    return int(a.fail_on_block and any(r["decision"] == "BLOCK" for r in results))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
