#!/usr/bin/env python3
"""Score an identity tenant export against the assessment standard.

Usage, from the project folder:
    assess.py STANDARD EXPORT [--json FILE] [--markdown FILE] [--now TIME] [--fail-under SCORE]

Each control in the standard names a check and its thresholds. A check returns PASS, PARTIAL or
GAP, one line of detail and the evidence it used. If the export lacks the section a check needs,
the control is NOT ASSESSED and is left out of the score, so a missing collector step never
looks like a pass. The exit code is 1 when --fail-under is given and the overall score is lower.
Standard library only.
"""
import argparse
import json
import sys
from datetime import datetime, timezone

PASS, PARTIAL, GAP, NA = "PASS", "PARTIAL", "GAP", "NOT ASSESSED"


def parse_time(text):
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def pct(part, whole):
    return 100.0 * part / whole if whole else 0.0


def short(items, limit=4):
    items = list(items)
    text = ", ".join(items[:limit])
    return text + (f" and {len(items) - limit} more" if len(items) > limit else "")


class Context:
    """The export plus the lists every check needs."""

    def __init__(self, std, data, now):
        self.std, self.data, self.now = std, data, now
        self.privileged = set(std["privilegedRoles"])
        self.strong = set(std["strongMethods"])
        self.weak = set(std["weakMethods"])
        self.break_glass = {u.lower() for u in data.get("breakGlass", [])}

    def section(self, *path):
        node = self.data
        for key in path:
            if not isinstance(node, dict) or key not in node:
                raise KeyError(".".join(path))
            node = node[key]
        return node

    def policies(self):
        return self.section("conditionalAccess", "policies")

    def users(self):
        return [u for u in self.section("users") if u.get("enabled", True)]

    def priv_assignments(self):
        return [a for a in self.section("roles", "assignments") if a["role"] in self.privileged]

    def admin_users(self):
        """Users, not service principals, who hold any privileged role."""
        names = {a["principal"].lower() for a in self.priv_assignments() if a["principalType"] == "user"}
        return [u for u in self.users() if u["upn"].lower() in names]


def band(value, pass_at, partial_at, higher_is_better=True):
    if higher_is_better:
        return PASS if value >= pass_at else PARTIAL if value >= partial_at else GAP
    return PASS if value <= pass_at else PARTIAL if value <= partial_at else GAP


# ---- Conditional Access -------------------------------------------------------------------

def grants(policy, need):
    grant = policy["grant"]
    built = grant.get("builtIn", [])
    if need == "block":
        return "block" in built
    if need == "mfa":
        return "mfa" in built or bool(grant.get("authStrength"))
    return bool(built) or bool(grant.get("authStrength"))


def ca_policy(ctx, p):
    cands = []
    for pol in ctx.policies():
        if pol["state"] == "disabled":
            continue
        if not set(p["targets"]) & set(pol["users"]["include"]) or "All" not in pol.get("apps", []):
            continue
        if not grants(pol, p["need"]):
            continue
        if p.get("clientAppTypes") and not set(p["clientAppTypes"]) <= set(pol.get("clientAppTypes", [])):
            continue
        cond = pol["conditions"]
        if p.get("signInRisk") and not cond.get("signInRiskLevels"):
            continue
        if p.get("userRisk") and not cond.get("userRiskLevels"):
            continue
        # A risk-based policy is not the baseline policy, so it cannot satisfy a baseline control.
        if not p.get("signInRisk") and not p.get("userRisk") and (cond.get("signInRiskLevels") or cond.get("userRiskLevels")):
            continue
        cands.append(pol)
    on = [c for c in cands if c["state"] == "enabled"]
    report = [c for c in cands if c["state"] != "enabled"]
    if on:
        pol = on[0]
        if p.get("strength") and not pol["grant"].get("authStrength"):
            return PARTIAL, f"{pol['id']} is on but asks for plain MFA, not an authentication strength", \
                [f"{pol['id']} {pol['name']}: state=enabled, grant={pol['grant']['builtIn']}, authStrength=none"]
        return PASS, f"{pol['id']} is on", [f"{pol['id']} {pol['name']}: state=enabled"]
    if report:
        pol = report[0]
        return PARTIAL, f"{pol['id']} matches but is only in report-only", \
            [f"{pol['id']} {pol['name']}: state={pol['state']}, since {pol.get('reportOnlySince')}"]
    return GAP, "no enabled or report-only policy matches", ["searched all policies, none match"]


def ca_exclusions(ctx, p):
    found = []
    for pol in ctx.policies():
        if pol["state"] == "disabled":
            continue
        for upn in pol["users"].get("excludeUsers", []):
            if upn.lower() not in ctx.break_glass:
                found.append(f"{pol['id']} excludes user {upn}")
        for grp in pol["users"].get("excludeGroups", []):
            found.append(f"{pol['id']} excludes group {grp}")
    status = band(len(found), p["pass"], p["partial"], higher_is_better=False)
    return status, f"{len(found)} exclusion(s) beyond break-glass", found or ["no exclusions beyond break-glass"]


def ca_report_only_age(ctx, p):
    old = []
    for pol in ctx.policies():
        if pol["state"] == "enabledForReportingButNotEnforced" and pol.get("reportOnlySince"):
            age = (ctx.now - parse_time(pol["reportOnlySince"])).days
            if age > p["maxDays"]:
                old.append(f"{pol['id']} {pol['name']}: report-only for {age} days")
    status = band(len(old), p["pass"], p["partial"], higher_is_better=False)
    return status, f"{len(old)} policy(ies) in report-only longer than {p['maxDays']} days", \
        old or ["no policy is stale"]


# ---- MFA ----------------------------------------------------------------------------------

def mfa_coverage(ctx, p):
    users = ctx.users()
    missing = [u["upn"] for u in users if not u["mfaRegistered"]]
    value = pct(len(users) - len(missing), len(users))
    return band(value, p["pass"], p["partial"]), \
        f"{len(users) - len(missing)} of {len(users)} registered ({value:.1f}%)", \
        [f"not registered: {short(missing, 6)}"] if missing else ["all registered"]


def mfa_admin(ctx, p):
    admins = ctx.admin_users()
    missing = [u["upn"] for u in admins if not u["mfaRegistered"]]
    value = pct(len(admins) - len(missing), len(admins))
    return band(value, p["pass"], p["partial"]), \
        f"{len(admins) - len(missing)} of {len(admins)} admins registered ({value:.1f}%)", \
        [f"admin without MFA: {short(missing)}"] if missing else ["all admins registered"]


def mfa_admin_strong(ctx, p):
    admins = ctx.admin_users()
    weak = [u["upn"] for u in admins if not ctx.strong & set(u["methods"])]
    value = pct(len(admins) - len(weak), len(admins))
    return band(value, p["pass"], p["partial"]), \
        f"{len(admins) - len(weak)} of {len(admins)} admins have a phishing-resistant method ({value:.1f}%)", \
        [f"no strong method: {short(weak, 6)}"] if weak else ["all admins have one"]


def mfa_weak_only(ctx, p):
    reg = [u for u in ctx.users() if u["mfaRegistered"]]
    weak = [u["upn"] for u in reg if u["methods"] and set(u["methods"]) <= ctx.weak]
    value = pct(len(weak), len(reg))
    return band(value, p["pass"], p["partial"], higher_is_better=False), \
        f"{len(weak)} of {len(reg)} registered users have only SMS or voice ({value:.1f}%)", \
        [f"SMS or voice only: {short(weak)}"] if weak else ["none"]


# ---- PIM and roles ------------------------------------------------------------------------

def pim_permanent_ga(ctx, p):
    perm = [a["principal"] for a in ctx.section("roles", "assignments")
            if a["role"] == p["role"] and a["assignment"] == "permanent"
            and a["principalType"] == "user" and a["principal"].lower() not in ctx.break_glass]
    status = band(len(perm), p["pass"], p["partial"], higher_is_better=False)
    return status, f"{len(perm)} permanent {p['role']} assignment(s) outside break-glass", \
        [f"permanent: {short(perm)}"] if perm else ["none"]


def pim_eligible_ratio(ctx, p):
    rows = [a for a in ctx.priv_assignments() if a["principal"].lower() not in ctx.break_glass]
    elig = [a for a in rows if a["assignment"] == "eligible"]
    value = pct(len(elig), len(rows))
    return band(value, p["pass"], p["partial"]), \
        f"{len(elig)} of {len(rows)} privileged assignments are eligible ({value:.1f}%)", \
        [f"permanent: {short(a['role'] + ' ' + a['principal'] for a in rows if a['assignment'] == 'permanent')}"]


def pim_settings(ctx, p):
    settings = {s["role"]: s for s in ctx.section("roles", "pimSettings")}
    no_mfa, soft = [], []
    for role in sorted(ctx.privileged):
        s = settings.get(role)
        if s is None:
            no_mfa.append(f"{role}: no setting found")
        elif not s["requireMfa"]:
            no_mfa.append(f"{role}: MFA not required (window {s['maxActivationHours']}h)")
        elif not s["requireJustification"] or s["maxActivationHours"] > p["maxHours"]:
            soft.append(f"{role}: justification={s['requireJustification']}, window {s['maxActivationHours']}h")
    if no_mfa:
        return GAP, f"{len(no_mfa)} role(s) do not require MFA on activation", no_mfa + soft
    if soft:
        return PARTIAL, f"{len(soft)} role(s) miss justification or have a long window", soft
    return PASS, "all privileged roles meet the activation settings", ["all roles checked"]


def pim_approval(ctx, p):
    settings = {s["role"]: s for s in ctx.section("roles", "pimSettings")}
    have = [r for r in p["roles"] if settings.get(r, {}).get("requireApproval")]
    status = PASS if len(have) == len(p["roles"]) else PARTIAL if have else GAP
    return status, f"{len(have)} of {len(p['roles'])} roles require approval", \
        [f"{r}: approval={settings.get(r, {}).get('requireApproval', 'unknown')}" for r in p["roles"]]


def pim_dedicated(ctx, p):
    users = {u["upn"].lower(): u for u in ctx.users()}
    # Guests are reported by ROLE-02, so only members are counted here.
    bad = sorted({a["principal"] for a in ctx.priv_assignments()
                  if a["principalType"] == "user" and a["principal"].lower() not in ctx.break_glass
                  and users.get(a["principal"].lower(), {}).get("userType") == "member"
                  and not users.get(a["principal"].lower(), {}).get("dedicatedAdmin")})
    status = band(len(bad), p["pass"], p["partial"], higher_is_better=False)
    return status, f"{len(bad)} privileged user(s) are not dedicated admin accounts", \
        [f"daily account holds a role: {short(bad)}"] if bad else ["none"]


def role_ga_count(ctx, p):
    names = {a["principal"] for a in ctx.section("roles", "assignments")
             if a["role"] == "Global Administrator" and a["principalType"] == "user"}
    n = len(names)
    if p["min"] <= n <= p["max"]:
        status = PASS
    elif n < p["min"] or n > p["partialMax"]:
        status = GAP
    else:
        status = PARTIAL
    return status, f"{n} accounts can reach Global Administrator", [short(sorted(names), 8)]


def role_non_user(ctx, p):
    users = {u["upn"].lower(): u for u in ctx.section("users")}
    guests, sps = [], []
    for a in ctx.priv_assignments():
        if a["principalType"] == "servicePrincipal":
            sps.append(f"{a['principal']} holds {a['role']} ({a['assignment']})")
        elif users.get(a["principal"].lower(), {}).get("userType") == "guest" or a.get("principalUserType") == "guest":
            guests.append(f"{a['principal']} holds {a['role']} ({a['assignment']})")
    if guests:
        return GAP, f"{len(guests)} guest(s) hold a privileged role", guests + sps
    if sps:
        return PARTIAL, f"{len(sps)} service principal(s) hold a privileged role", sps
    return PASS, "no guest or service principal holds a privileged role", ["none"]


def breakglass(ctx, p):
    n = len(ctx.break_glass)
    alert = ctx.section("monitoring").get("breakGlassSignInAlert")
    if n < p["min"]:
        return GAP, f"{n} break-glass account(s), at least {p['min']} needed", [f"alert={alert}"]
    if not alert:
        return PARTIAL, f"{n} break-glass accounts exist but no sign-in alert", [f"breakGlassSignInAlert={alert}"]
    return PASS, f"{n} break-glass accounts and a sign-in alert", [f"breakGlassSignInAlert={alert}"]


# ---- Access reviews -----------------------------------------------------------------------

def ar_review(ctx, p):
    rows = [r for r in ctx.section("accessReviews") if r["scope"] == p["scope"] and r["status"] == "active"]
    if not rows:
        return GAP, f"no active review of {p['scope']}", ["no matching review"]
    best = min(rows, key=lambda r: r["recurrenceDays"])
    ev = [f"{best['name']}: every {best['recurrenceDays']} days, last completed {best.get('lastCompleted')}"]
    return band(best["recurrenceDays"], p["passDays"], p["partialDays"], higher_is_better=False), \
        f"review repeats every {best['recurrenceDays']} days (target {p['passDays']})", ev


def ar_overdue(ctx, p):
    rows = ctx.section("accessReviews")
    total = sum(r["overdueInstances"] for r in rows)
    late = [f"{r['name']}: {r['overdueInstances']} overdue" for r in rows if r["overdueInstances"]]
    return band(total, p["pass"], p["partial"], higher_is_better=False), \
        f"{total} overdue review instance(s)", late or ["none overdue"]


# ---- Guests -------------------------------------------------------------------------------

def guest_policy(ctx, p):
    value = ctx.section("externalCollaboration")[p["field"]]
    status = PASS if value in p["pass"] else PARTIAL if value in p["partial"] else GAP
    return status, f"{p['field']} is {value}", [f"externalCollaboration.{p['field']} = {value}"]


def guests(ctx):
    return [u for u in ctx.users() if u["userType"] == "guest"]


def guest_stale(ctx, p):
    rows = guests(ctx)
    if rows and not any(u.get("lastSignIn") for u in rows):
        # No date on any guest means the collector could not read sign-in activity, not that all are stale.
        raise KeyError("guest lastSignIn")
    never = [u["upn"] for u in rows if not u.get("lastSignIn")]
    stale = [u["upn"] for u in rows if u.get("lastSignIn") and (ctx.now - parse_time(u["lastSignIn"])).days >= p["days"]]
    value = pct(len(stale) + len(never), len(rows))
    detail = f"{len(stale) + len(never)} of {len(rows)} guests inactive for {p['days']} days or more ({value:.1f}%)"
    if never:
        detail += f", {len(never)} with no sign-in on record"
    evidence = ([f"stale: {short(stale)}"] if stale else []) + ([f"no sign-in on record: {short(never)}"] if never else [])
    return band(value, p["pass"], p["partial"], higher_is_better=False), detail, evidence or ["none"]


def guest_sponsor(ctx, p):
    rows = guests(ctx)
    none = [u["upn"] for u in rows if not u.get("sponsor")]
    value = pct(len(none), len(rows))
    return band(value, p["pass"], p["partial"], higher_is_better=False), \
        f"{len(none)} of {len(rows)} guests have no sponsor ({value:.1f}%)", \
        [f"no sponsor: {short(none)}"] if none else ["none"]


CHECKS = {f.__name__: f for f in (
    ca_policy, ca_exclusions, ca_report_only_age, mfa_coverage, mfa_admin, mfa_admin_strong, mfa_weak_only,
    pim_permanent_ga, pim_eligible_ratio, pim_settings, pim_approval, pim_dedicated, role_ga_count,
    role_non_user, breakglass, ar_review, ar_overdue, guest_policy, guest_stale, guest_sponsor)}


def assess(std, data, now=None):
    if now is None:
        now = parse_time(data["meta"]["collectedAt"])
    ctx = Context(std, data, now)
    weights = std["scoring"]["severityWeight"]
    values = std["scoring"]["statusValue"]
    findings = []
    for ctl in std["controls"]:
        try:
            status, detail, evidence = CHECKS[ctl["check"]](ctx, ctl["params"])
        except KeyError as err:
            status, detail, evidence = NA, f"export has no data for {err.args[0]}", []
        findings.append({"id": ctl["id"], "domain": ctl["domain"], "title": ctl["title"],
                         "severity": ctl["severity"], "status": status, "detail": detail,
                         "evidence": evidence, "weight": weights[ctl["severity"]]})

    def score(rows):
        scored = [f for f in rows if f["status"] != NA]
        total = sum(f["weight"] for f in scored)
        return round(100.0 * sum(f["weight"] * values[f["status"]] for f in scored) / total, 1) if total else None

    overall = score(findings)
    label = next((r["label"] for r in std["scoring"]["ratings"] if overall is not None and overall >= r["min"]), "n/a")
    domains = {d: {"name": name, "score": score([f for f in findings if f["domain"] == d])}
               for d, name in std["domains"].items()}
    counts = {s: sum(1 for f in findings if f["status"] == s) for s in (PASS, PARTIAL, GAP, NA)}
    return {"tenant": data["meta"]["tenantName"], "collectedAt": data["meta"]["collectedAt"], "score": overall,
            "rating": label, "counts": counts, "domains": domains, "findings": findings}


def table(rows, headers):
    widths = [max(len(str(r[i])) for r in [headers] + rows) for i in range(len(headers))]
    line = lambda r: "  ".join(str(c).ljust(w) for c, w in zip(r, widths)).rstrip()
    return "\n".join([line(headers), line(["-" * w for w in widths])] + [line(r) for r in rows])


def render_text(result):
    out = [f"{result['tenant']}, collected {result['collectedAt']}", ""]
    out.append(table([[f["id"], f["severity"], f["status"], f["title"]] for f in result["findings"]],
                     ["CONTROL", "SEVERITY", "STATUS", "TITLE"]))
    out += ["", table([[d, v["name"], "n/a" if v["score"] is None else v["score"]] for d, v in result["domains"].items()],
                      ["DOMAIN", "NAME", "SCORE"])]
    c = result["counts"]
    out += ["", f"{c[PASS]} pass, {c[PARTIAL]} partial, {c[GAP]} gap, {c[NA]} not assessed",
            f"overall score {result['score']} ({result['rating']})"]
    return "\n".join(out)


def render_markdown(result):
    c = result["counts"]
    md = [f"# Identity posture assessment: {result['tenant']}", "",
          f"Collected {result['collectedAt']}. Overall score **{result['score']}** ({result['rating']}). "
          f"{c[PASS]} pass, {c[PARTIAL]} partial, {c[GAP]} gap, {c[NA]} not assessed.", "",
          "## Domain scores", "", "| Domain | Score |", "|---|---|"]
    md += [f"| {v['name']} | {'n/a' if v['score'] is None else v['score']} |" for v in result["domains"].values()]
    md += ["", "## Findings", "", "| Control | Severity | Status | Finding | Evidence |", "|---|---|---|---|---|"]
    for f in result["findings"]:
        md.append(f"| {f['id']} | {f['severity']} | {f['status']} | {f['title']}. {f['detail']} | "
                  f"{'; '.join(f['evidence']).replace('|', '/')} |")
    return "\n".join(md) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("standard")
    ap.add_argument("export")
    ap.add_argument("--json")
    ap.add_argument("--markdown")
    ap.add_argument("--now")
    ap.add_argument("--fail-under", type=float)
    args = ap.parse_args()
    with open(args.standard, encoding="utf-8") as h:
        std = json.load(h)
    with open(args.export, encoding="utf-8") as h:
        data = json.load(h)
    result = assess(std, data, parse_time(args.now) if args.now else None)
    print(render_text(result))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as h:
            json.dump(result, h, indent=2)
            h.write("\n")
    if args.markdown:
        with open(args.markdown, "w", encoding="utf-8") as h:
            h.write(render_markdown(result))
    if args.fail_under is not None and (result["score"] or 0) < args.fail_under:
        sys.exit(1)


if __name__ == "__main__":
    main()
