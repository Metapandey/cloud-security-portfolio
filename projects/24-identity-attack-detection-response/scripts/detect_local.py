#!/usr/bin/env python3
"""Run the four identity detections on sample sign-in and event data.

This is the same logic as queries/ID-01 to ID-04, written in Python so it runs anywhere and
can be tested. The KQL does the parsing of the raw Entra ID and Exchange tables. This script
reads the flat shape the KQL produces after parsing (see data/*.sample.json).

Usage:
    detect_local.py STANDARD SIGNINS_JSON EVENTS_JSON --now 2026-12-16T00:00:00Z
                    [--watchlists DIR] [--json OUT]

Detections:
    ID-01 password spray            one IP failing against many users in a window
    ID-02 suspicious OAuth consent  unapproved app with a high risk scope
    ID-03 privilege escalation      permanent privileged role assignment outside PIM
    ID-04 account compromise        sign-in from a new country plus a follow-on action
Exit code 1 when there are alerts, so it can gate a test.
"""
import argparse
import json
import sys

import idlib as lib


def detect_spray(std, signins, wl):
    p = lib.params(std, "ID-01")
    det = lib.detection(std, "ID-01")
    window = lib.parse_duration(p["window"]).total_seconds()
    codes = set(p["failureCodes"])
    bins = {}
    for row in signins:
        if row["result_type"] in codes:
            moment = lib.parse_time(row["time"])
            key = (row["ip"], int(moment.timestamp() // window))
            bins.setdefault(key, []).append((moment, row["user"]))
    alerts = []
    for (ip, slot), fails in bins.items():
        users = sorted({u for _, u in fails})
        if len(users) < int(p["minUsers"]):
            continue
        first = min(t for t, _ in fails)
        bin_end = (slot + 1) * window
        succeeded = sorted({
            r["user"] for r in signins
            if r["ip"] == ip and r["result_type"] == "0"
            and first <= lib.parse_time(r["time"]) and lib.parse_time(r["time"]).timestamp() < bin_end
        })
        severity = det["severity"]["success_in_window"] if succeeded else det["severity"]["base"]
        protected = [u for u in succeeded if u.lower() in wl["break_glass"] or u.lower() in wl["privileged"]]
        detail = f"{len(users)} users failed, {len(fails)} failures"
        detail += f", {len(succeeded)} succeeded" if succeeded else ", no success"
        alerts.append({
            "detection": "ID-01", "severity": severity, "escalate": bool(protected), "time": first,
            "entity": ip, "summary": detail,
            "targets": {"users": succeeded, "ips": [ip], "apps": [], "role_assignments": []},
        })
    return alerts


def detect_consent(std, events, wl):
    p = lib.params(std, "ID-02")
    risky = set(p["highRiskScopes"])
    alerts = []
    for ev in events:
        if ev["type"] != "consent" or ev["app_id"].lower() in wl["approved_apps"]:
            continue
        hit = sorted(set(ev["scopes"]) & risky)
        if not hit:
            continue
        kind = "admin consent" if ev["admin_consent"] else "user consent"
        alerts.append({
            "detection": "ID-02", "severity": "High", "escalate": bool(ev["admin_consent"]),
            "time": lib.parse_time(ev["time"]), "entity": f'{ev["user"]} -> {ev["app_name"]}',
            "summary": f'{kind}, high risk scopes: {", ".join(hit)}',
            "targets": {"users": [ev["user"]], "ips": [],
                        "apps": [{"name": ev["app_name"], "app_id": ev["app_id"]}], "role_assignments": []},
        })
    return alerts


def detect_privilege(std, events):
    p = lib.params(std, "ID-03")
    privileged, critical = set(p["privilegedRoles"]), set(p["criticalRoles"])
    alerts = []
    for ev in events:
        if ev["type"] != "role_assignment" or ev["assignment_type"] != "permanent" or ev["role"] not in privileged:
            continue
        reasons = []
        if ev["role"] in critical:
            reasons.append("critical role")
        if ev["target_is_guest"]:
            reasons.append("guest")
        if ev["target_age_days"] < int(p["newAccountDays"]):
            reasons.append(f'account {ev["target_age_days"]} days old')
        text = f'{ev["role"]} to {ev["target_user"]} by {ev["actor"]}, permanent'
        if reasons:
            text += f' ({", ".join(reasons)})'
        alerts.append({
            "detection": "ID-03", "severity": "High", "escalate": bool(reasons),
            "time": lib.parse_time(ev["time"]), "entity": ev["target_user"], "summary": text,
            "targets": {"users": [ev["target_user"]], "ips": [], "apps": [],
                        "role_assignments": [{"user": ev["target_user"], "role": ev["role"]}]},
        })
    return alerts


def external(address, internal):
    return address.split("@")[-1].lower() not in {d.lower() for d in internal}


def detect_compromise(std, signins, events, now):
    p = lib.params(std, "ID-04")
    baseline_span = lib.parse_duration(p["baselineDays"])
    signal_span = lib.parse_duration(p["signalWindow"])
    corr = lib.parse_duration(p["correlation"])
    start = now - signal_span
    alerts = []
    for row in signins:
        when = lib.parse_time(row["time"])
        if row["result_type"] != "0" or not (start <= when < now):
            continue
        history = [r for r in signins if r["user"] == row["user"] and r["result_type"] == "0"
                   and start - baseline_span <= lib.parse_time(r["time"]) < start]
        if len(history) < int(p["minBaseline"]) or row["country"] in {r["country"] for r in history}:
            continue
        actions = []
        for ev in events:
            if ev.get("user") != row["user"]:
                continue
            gap = lib.parse_time(ev["time"]) - when
            if not (lib.parse_duration("0m") <= gap <= corr):
                continue
            if ev["type"] == "mfa_method_added":
                actions.append(("mfa", f'new MFA method ({ev["method"]})', False))
            elif ev["type"] == "inbox_rule":
                out = bool(ev["forward_to"]) and external(ev["forward_to"], p["internalDomains"])
                if out or ev["delete_message"]:
                    label = "inbox rule forwarding outside" if out else "inbox rule deleting mail"
                    actions.append(("rule", label, out))
        if not actions:
            continue
        kinds = {a[0] for a in actions}
        escalate = len(kinds) >= 2 or any(a[2] for a in actions)
        alerts.append({
            "detection": "ID-04", "severity": "High", "escalate": escalate, "time": when,
            "entity": row["user"],
            "summary": f'new country {row["country"]} from {row["ip"]}, then ' + ", ".join(a[1] for a in actions),
            "targets": {"users": [row["user"]], "ips": [row["ip"]], "apps": [], "role_assignments": []},
        })
    return alerts


def run(std, signins, events, wl, now):
    alerts = (detect_spray(std, signins, wl) + detect_consent(std, events, wl)
              + detect_privilege(std, events) + detect_compromise(std, signins, events, now))
    alerts.sort(key=lambda a: (a["detection"], a["time"], a["entity"]))
    counter = {}
    for alert in alerts:
        counter[alert["detection"]] = counter.get(alert["detection"], 0) + 1
        alert["id"] = f'{alert["detection"]}-{counter[alert["detection"]]:02d}'
    return alerts


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("standard")
    ap.add_argument("signins")
    ap.add_argument("events")
    ap.add_argument("--now", required=True, help="end of the detection window, for example 2026-12-16T00:00:00Z")
    ap.add_argument("--watchlists", default="watchlists")
    ap.add_argument("--json", help="write the alerts to this file")
    args = ap.parse_args()
    std = lib.load_json(args.standard)
    signins, events = lib.load_json(args.signins), lib.load_json(args.events)
    now = lib.parse_time(args.now)
    alerts = run(std, signins, events, lib.watchlists(args.watchlists), now)
    print(f"{len(signins)} sign-in(s) and {len(events)} event(s) read, window ends {lib.fmt_time(now)}")
    names = {d["id"]: d["name"] for d in std["detections"]}
    rows = [(a["severity"], "yes" if a["escalate"] else "no", a["id"], lib.fmt_time(a["time"]), a["entity"], a["summary"])
            for a in alerts]
    rows.sort(key=lambda r: (lib.SEVERITY_ORDER[r[0]], r[1] != "yes", r[2]))
    if rows:
        lib.print_table(["SEVERITY", "ESCALATE", "ALERT", "TIME", "ENTITY", "SUMMARY"], rows)
    per = ", ".join(f"{d} {sum(1 for a in alerts if a['detection'] == d)}" for d in names)
    print(f"{len(alerts)} alert(s): {per}")
    if args.json:
        out = [dict(a, time=lib.fmt_time(a["time"])) for a in alerts]
        with open(args.json, "w", encoding="utf-8") as handle:
            json.dump(out, handle, indent=1)
            handle.write("\n")
        print(f"alerts written to {args.json}")
    return 1 if alerts else 0


if __name__ == "__main__":
    sys.exit(main())
