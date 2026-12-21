#!/usr/bin/env python3
"""Check a Microsoft 365 settings export against the baseline, with an exception register.

Usage, from the project folder:
    check_baseline.py STANDARD EXPORT [--exceptions FILE.csv] [--as-of YYYY-MM-DD]
                      [--json FILE] [--markdown FILE] [--fail-on Critical|High|Medium|Low]

Statuses:
    PASS         the setting meets the baseline
    FAIL         the setting does not meet the baseline and no valid exception covers it
    EXCEPTION    the setting fails, and a valid, unexpired exception covers it (counted as open risk)
    NOT CHECKED  the export has no value for the setting (left out of the score)

An exception is valid only when every required field is filled in, the dates make sense, it lasts no
longer than the policy allows and the control is not in a blocked severity. An expired or invalid
exception does not protect the control, and an exception on a control that passes is reported as stale.
Standard library only. The exit code is 0 unless --fail-on is given and a control at that severity or
above has status FAIL.
"""
import argparse
import csv
import datetime as dt
import json
import sys

SEVERITY_ORDER = ["Critical", "High", "Medium", "Low"]


def lookup(data, path):
    """Return (found, value). A key that is present with null is found, a missing key is not."""
    cur = data
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return False, None
        cur = cur[part]
    return True, cur


def short(value):
    if isinstance(value, list):
        if not value:
            return "none"
        shown = ", ".join(str(v) for v in value[:3])
        return f"{len(value)} item(s): {shown}" + (", ..." if len(value) > 3 else "")
    return "not set" if value is None else str(value)


def evaluate(control, export):
    """Return (status, evidence) for one control, ignoring exceptions."""
    rule = control["rule"]
    kind = rule["type"]
    when = rule.get("when")
    if when:
        found, cond = lookup(export, when["path"])
        if not found:
            return "NOT CHECKED", f"{when['path']} is missing from the export"
        if cond != when["eq"]:
            return "PASS", f"not applicable: {when['path']} is {cond}"
    if kind == "any_true":
        seen, hits = [], []
        for p in rule["paths"]:
            found, val = lookup(export, p)
            if found:
                seen.append(f"{p.split('.')[-1]}={val}")
                if val is True:
                    hits.append(p)
        if not seen:
            return "NOT CHECKED", "none of the settings are in the export"
        return ("PASS" if hits else "FAIL"), ", ".join(seen)
    found, val = lookup(export, control["path"])
    if not found:
        return "NOT CHECKED", f"{control['path']} is missing from the export"
    ev = f"{control['path']} = {short(val)}"
    if kind == "eq":
        ok = val == rule["value"]
    elif kind == "in":
        ok = val in rule["values"]
    elif kind == "empty":
        ok = isinstance(val, list) and not val
    elif kind in ("lte", "gte"):
        if val is None:
            return "FAIL", ev
        ok = val <= rule["value"] if kind == "lte" else val >= rule["value"]
    elif kind == "contains_all":
        have = {str(v) for v in (val or [])}
        missing = [v for v in rule["values"] if v not in have]
        ok = not missing
        if missing:
            ev += "; missing: " + ", ".join(missing)
    elif kind == "order_lte":
        found2, ref = lookup(export, rule["ref"])
        if not found2:
            return "NOT CHECKED", f"{rule['ref']} is missing from the export"
        scale = rule["scale"]
        if val not in scale or ref not in scale:
            return "FAIL", ev + f" (unknown value; reference {ref})"
        ok = scale.index(val) <= scale.index(ref)
        ev += f" (limit {ref})"
    else:
        raise ValueError(f"unknown rule type {kind}")
    return ("PASS" if ok else "FAIL"), ev


def parse_date(text):
    try:
        return dt.date.fromisoformat(text.strip())
    except (ValueError, AttributeError):
        return None


def load_exceptions(path):
    if not path:
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return [{k.strip(): (v or "").strip() for k, v in row.items()} for row in csv.DictReader(fh)]


def judge_exceptions(rows, std, as_of):
    """Add a state and a list of problems to every exception row."""
    policy = std["exceptionPolicy"]
    by_id = {c["id"]: c for c in std["controls"]}
    out = []
    for row in rows:
        problems = [f"{f} is empty" for f in policy["requiredFields"] if not row.get(f)]
        control = by_id.get(row.get("control_id", ""))
        if row.get("control_id") and control is None:
            problems.append("control does not exist")
        if control and control["severity"] in policy["blockedSeverities"]:
            problems.append(f"{control['severity']} controls cannot have an exception")
        start, end = parse_date(row.get("approved_on", "")), parse_date(row.get("expires_on", ""))
        if row.get("approved_on") and start is None:
            problems.append("approved_on is not a date")
        if row.get("expires_on") and end is None:
            problems.append("expires_on is not a date")
        if start and end:
            if end <= start:
                problems.append("expires_on is not after approved_on")
            elif (end - start).days > policy["maxDays"]:
                problems.append(f"lasts {(end - start).days} days, policy allows {policy['maxDays']}")
        state = "INVALID" if problems else "ACTIVE"
        if not problems and end < as_of:
            state, problems = "EXPIRED", [f"expired on {end}"]
        elif not problems and (end - as_of).days <= policy["warnDays"]:
            problems = [f"expires in {(end - as_of).days} days"]
        out.append({**row, "state": state, "problems": problems})
    return out


def run(std, export, rows, as_of):
    """Return (findings, register)."""
    register = judge_exceptions(rows, std, as_of)
    findings = []
    for c in std["controls"]:
        raw, evidence = evaluate(c, export)
        status, note = raw, ""
        mine = [r for r in register if r.get("control_id") == c["id"]]
        if raw == "FAIL" and mine:
            active = [r for r in mine if r["state"] == "ACTIVE"]
            if active:
                status = "EXCEPTION"
                note = f"{active[0]['exception_id']} until {active[0]['expires_on']}, owner {active[0]['owner']}"
            else:
                r = mine[0]
                note = f"{r['exception_id']} does not apply: {'; '.join(r['problems'])}"
        elif raw == "PASS" and mine:
            ids = ", ".join(r["exception_id"] for r in mine)
            for r in mine:
                r["stale"] = True
            note = f"stale exception {ids}: the control passes, remove it"
        findings.append({"id": c["id"], "area": c["area"], "title": c["title"], "severity": c["severity"],
                         "rawStatus": raw, "status": status, "evidence": evidence, "note": note,
                         "fix": c["fix"], "owner": c["owner"], "effortDays": c["effortDays"],
                         "rollout": c["rollout"]})
    for r in register:
        if r.get("stale"):
            r["state"] = "STALE"
            r["problems"] = ["the control passes, remove the exception"]
    return findings, register


def score(std, findings):
    w = std["scoring"]["severityWeight"]

    def pct(items):
        checked = [f for f in items if f["status"] != "NOT CHECKED"]
        total = sum(w[f["severity"]] for f in checked)
        good = sum(w[f["severity"]] for f in checked if f["status"] == "PASS")
        return round(100.0 * good / total, 1) if total else None

    by_area = {a: pct([f for f in findings if f["area"] == a]) for a in std["areas"]}
    overall = pct(findings)
    rating = next(r["label"] for r in std["scoring"]["ratings"] if overall is not None and overall >= r["min"])
    return overall, rating, by_area


def table(rows, headers):
    widths = [max(len(str(x)) for x in col) for col in zip(headers, *rows)]
    line = lambda r: "  ".join(str(x).ljust(w) for x, w in zip(r, widths)).rstrip()
    return "\n".join([line(headers), line(["-" * w for w in widths])] + [line(r) for r in rows])


def render_text(std, export, as_of, findings, register):
    overall, rating, by_area = score(std, findings)
    t = export.get("tenant", {})
    out = [f"{t.get('name', 'tenant')}, collected {t.get('collected', 'unknown')}, checked as of {as_of}", ""]
    out.append(table([[f["id"], f["severity"], f["status"], f["title"]] for f in findings],
                     ["CONTROL", "SEVERITY", "STATUS", "TITLE"]))
    out += ["", table([[a, std["areas"][a], "n/a" if s is None else s] for a, s in by_area.items()],
                      ["AREA", "NAME", "SCORE"])]
    notes = [[f["id"], f["note"]] for f in findings if f["note"]]
    if notes:
        out += ["", table(notes, ["CONTROL", "EXCEPTION NOTE"])]
    if register:
        out += ["", table([[r.get("exception_id", ""), r.get("control_id", ""), r["state"],
                            "; ".join(r["problems"]) or "ok"] for r in register],
                          ["EXCEPTION", "CONTROL", "STATE", "DETAIL"])]
    n = lambda s: sum(1 for f in findings if f["status"] == s)
    out += ["", f"{n('PASS')} pass, {n('FAIL')} fail, {n('EXCEPTION')} exception, {n('NOT CHECKED')} not checked",
            f"baseline score {overall} ({rating})"]
    return "\n".join(out)


def render_markdown(std, export, as_of, findings, register):
    overall, rating, by_area = score(std, findings)
    t = export.get("tenant", {})
    md = [f"# Microsoft 365 baseline report: {t.get('name', 'tenant')}", "",
          f"Collected {t.get('collected', 'unknown')}, checked as of {as_of}. Score {overall} ({rating}).", "",
          "| Area | Score |", "|---|---|"]
    md += [f"| {std['areas'][a]} | {'n/a' if s is None else s} |" for a, s in by_area.items()]
    md += ["", "## Findings that need action", "", "| Control | Severity | Status | Evidence | Fix | Owner |",
           "|---|---|---|---|---|---|"]
    for f in findings:
        if f["status"] in ("FAIL", "EXCEPTION"):
            md.append(f"| {f['id']} {f['title']} | {f['severity']} | {f['status']} | {f['evidence']} "
                      f"{('(' + f['note'] + ')') if f['note'] else ''} | `{f['fix']}` | {f['owner']} |")
    md += ["", "## Exception register", "", "| Exception | Control | State | Detail |", "|---|---|---|---|"]
    md += [f"| {r.get('exception_id', '')} | {r.get('control_id', '')} | {r['state']} | "
           f"{'; '.join(r['problems']) or 'ok'} |" for r in register]
    return "\n".join(md) + "\n"


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("standard")
    ap.add_argument("export")
    ap.add_argument("--exceptions")
    ap.add_argument("--as-of", help="date to judge expiry on, default today")
    ap.add_argument("--json")
    ap.add_argument("--markdown")
    ap.add_argument("--fail-on", choices=SEVERITY_ORDER)
    a = ap.parse_args(argv)
    std = json.load(open(a.standard, encoding="utf-8"))
    export = json.load(open(a.export, encoding="utf-8"))
    as_of = dt.date.fromisoformat(a.as_of) if a.as_of else dt.date.today()
    findings, register = run(std, export, load_exceptions(a.exceptions), as_of)
    print(render_text(std, export, as_of, findings, register))
    if a.json:
        overall, rating, by_area = score(std, findings)
        json.dump({"asOf": str(as_of), "score": overall, "rating": rating, "areas": by_area,
                   "findings": findings, "register": register}, open(a.json, "w"), indent=2)
    if a.markdown:
        open(a.markdown, "w", encoding="utf-8").write(render_markdown(std, export, as_of, findings, register))
    if a.fail_on:
        limit = SEVERITY_ORDER.index(a.fail_on)
        if any(f["status"] == "FAIL" and SEVERITY_ORDER.index(f["severity"]) <= limit for f in findings):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
