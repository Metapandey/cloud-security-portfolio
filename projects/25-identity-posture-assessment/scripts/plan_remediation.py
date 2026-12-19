#!/usr/bin/env python3
"""Turn assessment findings into a ranked remediation plan.

Usage, from the project folder:
    plan_remediation.py STANDARD FINDINGS [--markdown FILE]

Every PARTIAL or GAP finding becomes a plan row. Rows are ranked by wave first, then by priority, which is the
severity weight times 1.0 for a gap or 0.5 for a partial, then by effort (smaller first), then by control
ID. The wave comes from the severity in the standard. A quick win is a row with priority 3 or more and
2 days of effort or less. The last table shows the projected score after each wave, assuming every
row in that wave and the earlier waves ends as a PASS. It plans only and changes nothing.
Standard library only.
"""
import argparse
import json

import assess

GAP_FACTOR = {assess.GAP: 1.0, assess.PARTIAL: 0.5}


def build_plan(std, result):
    ctl = {c["id"]: c for c in std["controls"]}
    rows = []
    for f in result["findings"]:
        if f["status"] not in GAP_FACTOR:
            continue
        c = ctl[f["id"]]
        priority = f["weight"] * GAP_FACTOR[f["status"]]
        rows.append({"id": f["id"], "status": f["status"], "severity": f["severity"], "priority": priority,
                     "effort_days": c["effort_days"], "owner": c["owner"], "wave": std["waves"][f["severity"]],
                     "quickWin": priority >= 3 and c["effort_days"] <= 2, "fix": c["fix"],
                     "project": c["fixProject"], "title": f["title"]})
    wave_order = {std["waves"][s]: i for i, s in enumerate(("Critical", "High", "Medium", "Low"))}
    rows.sort(key=lambda r: (wave_order[r["wave"]], -r["priority"], r["effort_days"], r["id"]))
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    return rows


def projected_scores(std, result, rows):
    """Score after each wave if all its rows (and earlier waves) become a PASS."""
    order = []
    for sev in ("Critical", "High", "Medium", "Low"):
        wave = std["waves"][sev]
        if wave not in order:
            order.append(wave)
    fixed, out = set(), []
    for wave in order:
        fixed |= {r["id"] for r in rows if r["wave"] == wave}
        scored = [f for f in result["findings"] if f["status"] != assess.NA]
        total = sum(f["weight"] for f in scored)
        got = sum(f["weight"] * (1.0 if f["id"] in fixed else std["scoring"]["statusValue"][f["status"]])
                  for f in scored)
        days = sum(r["effort_days"] for r in rows if r["wave"] == wave)
        out.append((wave, len([r for r in rows if r["wave"] == wave]), days, round(100.0 * got / total, 1)))
    return out


def render_text(rows, waves):
    body = [[r["rank"], r["id"], r["status"], r["priority"], r["effort_days"], "yes" if r["quickWin"] else "",
             r["wave"].split(" (")[0], r["title"]] for r in rows]
    text = [assess.table(body, ["RANK", "CONTROL", "STATUS", "PRIORITY", "DAYS", "QUICK", "WAVE", "TITLE"]), "",
            assess.table([[w, n, d, s] for w, n, d, s in waves], ["WAVE", "ROWS", "EFFORT DAYS", "SCORE AFTER"])]
    return "\n".join(text)


def render_markdown(rows, waves):
    md = ["# Ranked remediation plan", "", "| Rank | Control | Status | Priority | Effort (days) | Owner | Wave | Fix | Project |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['rank']} | {r['id']} | {r['status']} | {r['priority']} | {r['effort_days']} | {r['owner']} | "
                  f"{r['wave']}{' (quick win)' if r['quickWin'] else ''} | {r['fix']} | {r['project']} |")
    md += ["", "## Projected score by wave", "", "| Wave | Rows | Effort (days) | Score after |", "|---|---|---|---|"]
    md += [f"| {w} | {n} | {d} | {s} |" for w, n, d, s in waves]
    return "\n".join(md) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("standard")
    ap.add_argument("findings")
    ap.add_argument("--markdown")
    args = ap.parse_args()
    with open(args.standard, encoding="utf-8") as h:
        std = json.load(h)
    with open(args.findings, encoding="utf-8") as h:
        result = json.load(h)
    rows = build_plan(std, result)
    waves = projected_scores(std, result, rows)
    print(render_text(rows, waves))
    print(f"\n{len(rows)} row(s), {sum(r['effort_days'] for r in rows)} effort days in total, "
          f"{sum(1 for r in rows if r['quickWin'])} quick win(s)")
    if args.markdown:
        with open(args.markdown, "w", encoding="utf-8") as h:
            h.write(render_markdown(rows, waves))


if __name__ == "__main__":
    main()
