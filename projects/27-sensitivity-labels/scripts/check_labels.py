#!/usr/bin/env python3
"""Check a sensitivity label configuration export against the label standard, with an exception register.

Usage, from the project folder:
    check_labels.py STANDARD EXPORT [--exceptions FILE.csv] [--as-of YYYY-MM-DD]
                    [--json FILE] [--markdown FILE] [--fail-on Critical|High|Medium|Low]

Statuses:
    PASS         the configuration meets the standard
    FAIL         it does not, and no valid exception covers it
    EXCEPTION    it does not, and a valid, unexpired exception covers it (still counted as open risk)
    NOT CHECKED  the export has no value for the setting (left out of the score)

An exception is valid only when every required field is filled in, the dates make sense, it lasts no
longer than the policy allows and the control is not in a blocked severity. An expired or invalid
exception does not protect the control, and an exception on a control that passes is reported as stale.
Each control names a check function in this file. Standard library only. The exit code is 0 unless
--fail-on is given and a control at that severity or above has status FAIL.
"""
import argparse
import csv
import datetime as dt
import json
import sys

SEVERITY_ORDER = ["Critical", "High", "Medium", "Low"]
ALL_LOCATIONS = {"Exchange", "SharePoint", "OneDrive"}


# ---------------------------------------------------------------- helpers

def tier_map(std):
    return {l["name"]: l["tier"] for l in std["taxonomy"]}


def parents(labels):
    return {l["parent"] for l in labels if l.get("parent")}


def leaves(labels):
    """Labels that can be applied to content: those that are not the parent of another label."""
    p = parents(labels)
    return [l for l in labels if l["name"] not in p]


def setting(export, key):
    """Return (found, value) for a tenant setting. A key that is present with false is found."""
    ts = export.get("tenantSettings", {})
    return (key in ts), ts.get(key)


def names(items):
    return ", ".join(items) if items else "none"


# ---------------------------------------------------------------- checks
# Each check takes (std, export, as_of) and returns (status, evidence).

def tax_01(std, export, as_of):
    top = [l["name"] for l in export["labels"] if not l.get("parent")]
    lim = std["limits"]["maxTopLevel"]
    return ("PASS" if len(top) <= lim else "FAIL"), f"{len(top)} top-level labels (limit {lim})"


def tax_02(std, export, as_of):
    counts = {}
    for l in export["labels"]:
        if l.get("parent"):
            counts[l["parent"]] = counts.get(l["parent"], 0) + 1
    lim = std["limits"]["maxSublabels"]
    worst = max(counts.values()) if counts else 0
    return ("PASS" if worst <= lim else "FAIL"), f"largest group has {worst} sublabels (limit {lim})"


def tax_03(std, export, as_of):
    labels = export["labels"]
    prios = [l["priority"] for l in labels]
    dupes = sorted({p for p in prios if prios.count(p) > 1})
    if dupes:
        return "FAIL", "duplicate priority " + ", ".join(str(d) for d in dupes)
    tiers = tier_map(std)
    known = sorted((l for l in labels if l["name"] in tiers), key=lambda l: l["priority"])
    for a, b in zip(known, known[1:]):
        if tiers[b["name"]] < tiers[a["name"]]:
            return "FAIL", f"{b['name']} (tier {tiers[b['name']]}) sits above {a['name']} (tier {tiers[a['name']]})"
    by = {l["name"]: l for l in labels}
    for l in labels:
        if l.get("parent") in by and by[l["parent"]]["priority"] > l["priority"]:
            return "FAIL", f"parent {l['parent']} sits above its sublabel {l['name']}"
    return "PASS", f"{len(labels)} labels in order, priorities unique"


def tax_04(std, export, as_of):
    lim = std["limits"]["maxTooltipLength"]
    bad = []
    for l in export["labels"]:
        if not (l.get("tooltip") or "").strip():
            bad.append(f"{l['name']} has no tooltip")
        elif len(l["tooltip"]) > lim:
            bad.append(f"{l['name']} tooltip is {len(l['tooltip'])} characters")
        if not (l.get("description") or "").strip():
            bad.append(f"{l['name']} has no description")
    return ("FAIL" if bad else "PASS"), "; ".join(bad) if bad else "all tooltips and descriptions set"


def tax_05(std, export, as_of):
    known = {l["name"] for l in std["taxonomy"]}
    extra = [l["name"] for l in export["labels"] if l["name"] not in known]
    return ("FAIL" if extra else "PASS"), ("outside the standard: " + names(extra)) if extra else "no extra labels"


def tax_06(std, export, as_of):
    have = {l["name"] for l in export["labels"]}
    missing = [l["name"] for l in std["taxonomy"] if l["name"] not in have]
    return ("FAIL" if missing else "PASS"), ("missing: " + names(missing)) if missing else "all labels present"


def pol_01(std, export, as_of):
    published = {n for p in export["policies"] for n in p["labels"]}
    unpublished = [l["name"] for l in export["labels"] if l["name"] not in published]
    return ("FAIL" if unpublished else "PASS"), ("not published: " + names(unpublished)) if unpublished else "all labels published"


def _all_staff(std, export):
    name = std["publishing"]["allStaffPolicy"]
    return next((p for p in export["policies"] if p["name"] == name), None), name


def pol_02(std, export, as_of):
    pol, name = _all_staff(std, export)
    if pol is None:
        return "FAIL", f"policy {name} is not in the export"
    want = next(l["name"] for l in std["taxonomy"] if l.get("default"))
    got = pol.get("defaultLabel")
    return ("PASS" if got == want else "FAIL"), f"{name} default label = {got or 'none'} (expected {want})"


def pol_03(std, export, as_of):
    pol, name = _all_staff(std, export)
    if pol is None:
        return "FAIL", f"policy {name} is not in the export"
    return ("PASS" if pol.get("mandatory") is True else "FAIL"), f"{name} mandatory = {pol.get('mandatory')}"


def _every_policy(export, key, label):
    off = [p["name"] for p in export["policies"] if p.get(key) is not True]
    return ("FAIL" if off else "PASS"), (f"{label} is off in: " + names(off)) if off else f"{label} is on in all {len(export['policies'])} policies"


def pol_04(std, export, as_of):
    return _every_policy(export, "requireDowngradeJustification", "downgrade justification")


def pol_05(std, export, as_of):
    return _every_policy(export, "emailInheritAttachmentLabel", "attachment inheritance")


def pol_06(std, export, as_of):
    bad = [p["name"] for p in export["policies"] if p.get("scope", {}).get("type") != "Group"]
    return ("FAIL" if bad else "PASS"), ("not group scoped: " + names(bad)) if bad else "all policies are group scoped"


def pro_01(std, export, as_of):
    tiers = tier_map(std)
    bad = [l["name"] for l in leaves(export["labels"])
           if tiers.get(l["name"]) == 3 and not (l.get("encryption") or {}).get("enabled")]
    return ("FAIL" if bad else "PASS"), ("no encryption: " + names(bad)) if bad else "tier 3 labels encrypt"


def pro_02(std, export, as_of):
    lim = std["limits"]["maxOfflineDays"]
    bad = []
    for l in export["labels"]:
        enc = l.get("encryption") or {}
        if enc.get("enabled"):
            days = enc.get("offlineDays")
            if days is None or days > lim:
                bad.append(f"{l['name']} {'unlimited' if days is None else str(days) + ' days'}")
    return ("FAIL" if bad else "PASS"), ("offline access: " + "; ".join(bad)) if bad else f"offline access {lim} days or less"


def pro_03(std, export, as_of):
    bad = [l["name"] for l in export["labels"]
           for r in (l.get("encryption") or {}).get("rights", []) if r.get("who") == "AuthenticatedUsers"]
    return ("FAIL" if bad else "PASS"), ("any authenticated user: " + names(bad)) if bad else "no label names any authenticated user"


def pro_04(std, export, as_of):
    tiers = tier_map(std)
    bad = [l["name"] for l in leaves(export["labels"])
           if tiers.get(l["name"], 0) >= 2 and not ((l.get("marking") or {}).get("footer") or "").strip()]
    return ("FAIL" if bad else "PASS"), ("no footer: " + names(bad)) if bad else "tier 2 and 3 labels carry a footer"


def pro_05(std, export, as_of):
    f1, on = setting(export, "superUserFeature")
    f2, grp = setting(export, "superUserRecoveryGroup")
    if not (f1 and f2):
        return "NOT CHECKED", "superUserFeature or superUserRecoveryGroup is missing from the export"
    ok = on is True and bool(grp)
    return ("PASS" if ok else "FAIL"), f"super user feature = {on}, recovery group = {grp or 'none'}"


def pro_06(std, export, as_of):
    found, v = setting(export, "officeFilesInSharePointOneDrive")
    if not found:
        return "NOT CHECKED", "officeFilesInSharePointOneDrive is missing from the export"
    return ("PASS" if v is True else "FAIL"), f"labels for Office files in SharePoint and OneDrive = {v}"


def con_01(std, export, as_of):
    found, v = setting(export, "containerLabelsEnabled")
    if not found:
        return "NOT CHECKED", "containerLabelsEnabled is missing from the export"
    return ("PASS" if v is True else "FAIL"), f"container labels enabled = {v}"


def _containers(std, export):
    tiers = tier_map(std)
    return [l for l in export["labels"] if {"Site", "UnifiedGroup"} & set(l.get("contentTypes", [])) and l.get("container")], tiers


def con_02(std, export, as_of):
    cont, tiers = _containers(std, export)
    if not cont:
        return "FAIL", "no label can be applied to a team, group or site"
    top = max(tiers.get(l["name"], 0) for l in cont)
    bad = []
    for l in cont:
        if tiers.get(l["name"], 0) == top:
            c = l["container"]
            if c.get("guestAccess") is not False or c.get("externalSharing") != "Disabled":
                bad.append(f"{l['name']} guests={c.get('guestAccess')} sharing={c.get('externalSharing')}")
    return ("FAIL" if bad else "PASS"), ("; ".join(bad)) if bad else f"top container label (tier {top}) blocks guests and sharing"


def con_03(std, export, as_of):
    cont, tiers = _containers(std, export)
    bad = []
    for l in cont:
        if tiers.get(l["name"], 0) >= 2:
            c = l["container"]
            if c.get("privacy") != "Private" or c.get("unmanagedDeviceAccess") not in ("Limited", "Blocked"):
                bad.append(f"{l['name']} privacy={c.get('privacy')} unmanaged={c.get('unmanagedDeviceAccess')}")
    return ("FAIL" if bad else "PASS"), ("; ".join(bad)) if bad else "tier 2 and 3 containers are private and limit unmanaged devices"


def aut_01(std, export, as_of):
    covered = {r["sit"] for p in export["autoLabelPolicies"] for r in p.get("rules", [])}
    missing = [s for s in std["requiredSensitiveInfoTypes"] if s not in covered]
    return ("FAIL" if missing else "PASS"), ("no policy for: " + "; ".join(missing)) if missing else "all required types covered"


def aut_02(std, export, as_of):
    lim = std["limits"]["maxSimulationDays"]
    bad = []
    for p in export["autoLabelPolicies"]:
        if p["mode"] == "Simulation":
            since = dt.date.fromisoformat(p["modeSince"])
            age = (as_of - since).days
            if age > lim:
                bad.append(f"{p['name']} {age} days")
    return ("FAIL" if bad else "PASS"), ("in simulation too long: " + "; ".join(bad)) if bad else f"no simulation older than {lim} days"


def _enforcing(export):
    return [p for p in export["autoLabelPolicies"] if p["mode"] == "Enable"]


def aut_03(std, export, as_of):
    pols = _enforcing(export)
    if not pols:
        return "FAIL", "no enforcing auto-labeling policy"
    lim = std["limits"]["minConfidence"]
    bad = [f"{p['name']} {r['minConfidence']}" for p in pols for r in p.get("rules", []) if r["minConfidence"] < lim]
    return ("FAIL" if bad else "PASS"), ("confidence below " + str(lim) + ": " + "; ".join(bad)) if bad else f"all enforcing rules at {lim} or more"


def aut_04(std, export, as_of):
    pols = _enforcing(export)
    if not pols:
        return "FAIL", "no enforcing auto-labeling policy"
    bad = [f"{p['name']} covers {names(sorted(set(p['locations'])))}" for p in pols if not ALL_LOCATIONS <= set(p["locations"])]
    return ("FAIL" if bad else "PASS"), "; ".join(bad) if bad else "all enforcing policies cover three locations"


def ops_01(std, export, as_of):
    found, v = setting(export, "auditLogIngestion")
    if not found:
        return "NOT CHECKED", "auditLogIngestion is missing from the export"
    return ("PASS" if v is True else "FAIL"), f"audit log ingestion = {v}"


def ops_02(std, export, as_of):
    found, v = setting(export, "labelActivityToWorkspace")
    if not found:
        return "NOT CHECKED", "labelActivityToWorkspace is missing from the export"
    return ("PASS" if v is True else "FAIL"), f"label activity to workspace = {v}"


def ops_03(std, export, as_of):
    bad = [p["name"] for p in export["policies"] if not (p.get("helpUrl") or "").strip()]
    return ("FAIL" if bad else "PASS"), ("no help link: " + names(bad)) if bad else "every policy has a help link"


CHECKS = {name: fn for name, fn in globals().items()
          if name[:4] in ("tax_", "pol_", "pro_", "con_", "aut_", "ops_") and callable(fn)}


def evaluate(control, std, export, as_of):
    fn = CHECKS[control["check"]]
    return fn(std, export, as_of)


# ---------------------------------------------------------------- exceptions and scoring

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
        raw, evidence = evaluate(c, std, export, as_of)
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
            for r in mine:
                r["stale"] = True
            note = f"stale exception {', '.join(r['exception_id'] for r in mine)}: the control passes, remove it"
        findings.append({"id": c["id"], "area": c["area"], "title": c["title"], "severity": c["severity"],
                         "rawStatus": raw, "status": status, "evidence": evidence, "note": note,
                         "fix": c["fix"], "owner": c["owner"], "effortDays": c["effortDays"], "rollout": c["rollout"]})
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


# ---------------------------------------------------------------- output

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
            f"label standard score {overall} ({rating})"]
    return "\n".join(out)


def render_markdown(std, export, as_of, findings, register):
    overall, rating, by_area = score(std, findings)
    t = export.get("tenant", {})
    md = [f"# Sensitivity label report: {t.get('name', 'tenant')}", "",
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
    ap.add_argument("--as-of", help="date to judge expiry and simulation age on, default today")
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
