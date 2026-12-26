#!/usr/bin/env python3
"""Check a DLP, retention and sharing configuration export against the standard, with an exception register.

Usage, from the project folder:
    check_dlp.py STANDARD EXPORT [--exceptions FILE.csv] [--as-of YYYY-MM-DD]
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
ALL_LOCATIONS = {"Exchange", "SharePoint", "OneDrive", "Teams"}
BLOCKING = ("block", "block_override")
DELETING = ("Delete", "KeepAndDelete")


# ---------------------------------------------------------------- helpers

def setting(export, key):
    """Return (found, value) for a tenant setting. A key that is present with false is found."""
    ts = export.get("tenantSettings", {})
    return (key in ts), ts.get(key)


def names(items):
    return ", ".join(items) if items else "none"


def enforcing(export):
    return [p for p in export["dlpPolicies"] if p["mode"] == "Enable"]


def date_or_none(text):
    try:
        return dt.date.fromisoformat(text)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- checks
# Each check takes (std, export, as_of) and returns (status, evidence).

def dlp_01(std, export, as_of):
    covered = {r["sit"] for p in export["dlpPolicies"] if ALL_LOCATIONS <= set(p["locations"])
               for r in p["rules"] if r.get("sit")}
    missing = [s for s in std["requiredSensitiveInfoTypes"] if s not in covered]
    return ("FAIL" if missing else "PASS"), ("not covered on all four locations: " + "; ".join(missing)) if missing else "all required types covered on four locations"


def dlp_02(std, export, as_of):
    lim = std["limits"]["maxSimulationDays"]
    bad = []
    for p in export["dlpPolicies"]:
        if p["mode"] != "Enable":
            since = date_or_none(p.get("modeSince"))
            age = (as_of - since).days if since else None
            if age is None or age > lim:
                bad.append(f"{p['name']} {'age unknown' if age is None else str(age) + ' days'}")
    return ("FAIL" if bad else "PASS"), ("in test mode too long: " + "; ".join(bad)) if bad else f"no policy in test mode for more than {lim} days"


def dlp_03(std, export, as_of):
    pols = enforcing(export)
    if not pols:
        return "FAIL", "no policy is in Enable mode"
    lim = std["limits"]["minConfidence"]
    bad = [f"{p['name']} / {r['name']} at {r['minConfidence']}" for p in pols for r in p["rules"]
           if r.get("sit") and r["minConfidence"] < lim]
    return ("FAIL" if bad else "PASS"), ("confidence below " + str(lim) + ": " + "; ".join(bad)) if bad else f"all enforcing rules at {lim} or more"


def dlp_04(std, export, as_of):
    have = {r["sit"] for p in enforcing(export) for r in p["rules"]
            if r.get("sit") and r["audience"] == "external" and r["action"] in BLOCKING}
    missing = [s for s in std["mustBlockExternal"] if s not in have]
    return ("FAIL" if missing else "PASS"), ("no enforcing block for: " + "; ".join(missing)) if missing else "cards and patient data are blocked for outsiders"


def _rules(export, only_enforcing=True):
    pols = enforcing(export) if only_enforcing else export["dlpPolicies"]
    return [(p, r) for p in pols for r in p["rules"]]


def dlp_05(std, export, as_of):
    bad = [f"{p['name']} / {r['name']}" for p, r in _rules(export)
           if r["action"] == "block_override" and r.get("overrideRequiresJustification") is not True]
    return ("FAIL" if bad else "PASS"), ("override without justification: " + "; ".join(bad)) if bad else "every override needs a justification"


def dlp_06(std, export, as_of):
    bad = [f"{p['name']} / {r['name']}" for p, r in _rules(export)
           if r["action"] in BLOCKING + ("tip",) and r.get("notifyUser") is not True]
    return ("FAIL" if bad else "PASS"), ("no user notice: " + "; ".join(bad)) if bad else "every enforcing rule tells the user"


def dlp_07(std, export, as_of):
    bad = [f"{p['name']} / {r['name']}" for p, r in _rules(export)
           if r["action"] in BLOCKING and r.get("alert") is not True]
    return ("FAIL" if bad else "PASS"), ("no alert: " + "; ".join(bad)) if bad else "every blocking rule raises an alert"


def dlp_08(std, export, as_of):
    bad = [p["name"] for p in enforcing(export) if p.get("scope", {}).get("type") != "All"]
    return ("FAIL" if bad else "PASS"), ("not scoped to all users: " + names(bad)) if bad else "every enforcing policy covers all users"


def ret_01(std, export, as_of):
    lim = std["limits"]["maxTeamsRetentionDays"]
    for p in export["retentionPolicies"]:
        if {"TeamsChat", "TeamsChannel"} <= set(p["locations"]):
            if p.get("enabled") is False:
                return "FAIL", f"{p['name']} is disabled, so it deletes nothing"
            if p["action"] in DELETING and p["durationDays"] <= lim:
                return "PASS", f"{p['name']} deletes after {p['durationDays']} days"
            return "FAIL", f"{p['name']} is {p['action']} for {p['durationDays']} days (needs a delete action and {lim} days or fewer)"
    return "FAIL", "no policy covers both TeamsChat and TeamsChannel"


def ret_02(std, export, as_of):
    hit = [p["name"] for p in export["retentionPolicies"] if "Exchange" in p["locations"] and p.get("enabled") is not False]
    return ("PASS" if hit else "FAIL"), (f"mailbox policy: {names(hit)}" if hit else "no enabled retention policy covers Exchange")


def ret_03(std, export, as_of):
    bad = [l["name"] for l in export["retentionLabels"]
           if not (l.get("durationDays") == "unlimited" or (isinstance(l.get("durationDays"), int) and l["durationDays"] > 0)) or l.get("action") not in ("Keep", "Delete", "KeepAndDelete")]
    return ("FAIL" if bad else "PASS"), ("incomplete: " + names(bad)) if bad else f"{len(export['retentionLabels'])} labels have a period and an action"


def ret_04(std, export, as_of):
    bad = [l["name"] for l in export["retentionLabels"]
           if l.get("record") and l.get("action") in DELETING and l.get("dispositionReview") is not True]
    return ("FAIL" if bad else "PASS"), ("record deletes without review: " + names(bad)) if bad else "record labels that delete have a disposition review"


def ret_05(std, export, as_of):
    bad = [l["name"] for l in export["retentionLabels"] if l.get("published") is not True]
    return ("FAIL" if bad else "PASS"), ("not published: " + names(bad)) if bad else "every retention label is published"


def ret_06(std, export, as_of):
    lim = std["limits"]["minDeleteDays"]
    items = [(p["name"], p) for p in export["retentionPolicies"]] + [(l["name"], l) for l in export["retentionLabels"]]
    bad = [f"{n} {i['durationDays']} days" for n, i in items if i["action"] in DELETING and i["durationDays"] < lim]
    return ("FAIL" if bad else "PASS"), ("deletes too soon: " + "; ".join(bad)) if bad else f"nothing deletes before {lim} days"


def shr_01(std, export, as_of):
    f1, cap = setting(export, "sharePointSharingCapability")
    if not f1:
        return "NOT CHECKED", "sharePointSharingCapability is missing from the export"
    if cap != "ExternalUserAndGuestSharing":
        return "PASS", f"sharing capability {cap}, Anyone links are not allowed"
    days = export.get("tenantSettings", {}).get("anyoneLinkExpireDays", 0)
    lim = std["limits"]["maxAnyoneLinkExpiryDays"]
    ok = isinstance(days, int) and 1 <= days <= lim
    return ("PASS" if ok else "FAIL"), f"Anyone links allowed, expire after {days or 'never'} days (limit {lim})"


def shr_02(std, export, as_of):
    found, v = setting(export, "defaultSharingLinkType")
    if not found:
        return "NOT CHECKED", "defaultSharingLinkType is missing from the export"
    return ("PASS" if v == "Direct" else "FAIL"), f"default sharing link type = {v}"


def shr_03(std, export, as_of):
    found, v = setting(export, "showEveryoneExceptExternalUsersClaim")
    if not found:
        return "NOT CHECKED", "showEveryoneExceptExternalUsersClaim is missing from the export"
    return ("PASS" if v is False else "FAIL"), f"Everyone except external users offered = {v}"


def shr_04(std, export, as_of):
    f1, req = setting(export, "externalUserExpirationRequired")
    f2, days = setting(export, "externalUserExpireInDays")
    if not (f1 and f2):
        return "NOT CHECKED", "externalUserExpirationRequired or externalUserExpireInDays is missing from the export"
    lim = std["limits"]["maxGuestExpiryDays"]
    ok = req is True and isinstance(days, int) and days <= lim
    return ("PASS" if ok else "FAIL"), f"guest expiry required = {req}, after {days} days (limit {lim})"


def shr_05(std, export, as_of):
    found, v = setting(export, "sharingDomainRestrictionMode")
    if not found:
        return "NOT CHECKED", "sharingDomainRestrictionMode is missing from the export"
    return ("PASS" if v in ("AllowList", "BlockList") else "FAIL"), f"domain restriction mode = {v}"


def dsc_01(std, export, as_of):
    if "cases" not in export:
        return "NOT CHECKED", "cases is missing from the export"
    age_lim, rev_lim = std["limits"]["maxCaseAgeDays"], std["limits"]["maxCaseReviewDays"]
    bad = []
    for c in export["cases"]:
        if c["status"] != "Active":
            continue
        age = (as_of - dt.date.fromisoformat(c["createdOn"])).days
        last = date_or_none(c.get("lastReviewed"))
        since_review = (as_of - last).days if last else None
        if age > age_lim and (since_review is None or since_review > rev_lim):
            bad.append(f"{c['name']} open {age} days, " + ("never reviewed" if last is None else f"last review {since_review} days ago"))
    return ("FAIL" if bad else "PASS"), ("; ".join(bad)) if bad else "no active case is old and unreviewed"


def _role(export, role):
    for g in export.get("roleGroups", []):
        if g["name"] == role:
            return g["members"]
    return None


def dsc_02(std, export, as_of):
    n = _role(export, "Content Explorer Content Viewer")
    if n is None:
        return "NOT CHECKED", "Content Explorer Content Viewer is missing from roleGroups"
    lim = std["limits"]["maxContentViewers"]
    return ("PASS" if n <= lim else "FAIL"), f"{n} members (limit {lim})"


def dsc_03(std, export, as_of):
    n = _role(export, "eDiscovery Manager")
    if n is None:
        return "NOT CHECKED", "eDiscovery Manager is missing from roleGroups"
    lim = std["limits"]["maxDiscoveryManagers"]
    return ("PASS" if n <= lim else "FAIL"), f"{n} members (limit {lim})"


def ops_01(std, export, as_of):
    found, v = setting(export, "auditLogIngestion")
    if not found:
        return "NOT CHECKED", "auditLogIngestion is missing from the export"
    return ("PASS" if v is True else "FAIL"), f"audit log ingestion = {v}"


def ops_02(std, export, as_of):
    found, v = setting(export, "dlpAlertsToWorkspace")
    if not found:
        return "NOT CHECKED", "dlpAlertsToWorkspace is missing from the export"
    return ("PASS" if v is True else "FAIL"), f"DLP alerts to workspace = {v}"


def ops_03(std, export, as_of):
    if any("helpUrl" not in p for p in export["dlpPolicies"]):
        return "NOT CHECKED", "helpUrl is missing from the export for at least one policy"
    bad = [p["name"] for p in export["dlpPolicies"] if not (p.get("helpUrl") or "").strip()]
    return ("FAIL" if bad else "PASS"), ("no help link: " + names(bad)) if bad else "every policy has a help link"


CHECKS = {name: fn for name, fn in globals().items()
          if name[:4] in ("dlp_", "ret_", "shr_", "dsc_", "ops_") and callable(fn)}


def evaluate(control, std, export, as_of):
    return CHECKS[control["check"]](std, export, as_of)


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
            f"data protection standard score {overall} ({rating})"]
    return "\n".join(out)


def render_markdown(std, export, as_of, findings, register):
    overall, rating, by_area = score(std, findings)
    t = export.get("tenant", {})
    md = [f"# DLP, retention and sharing report: {t.get('name', 'tenant')}", "",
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
    ap.add_argument("--as-of", help="date to judge expiry and test mode age on, default today")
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
