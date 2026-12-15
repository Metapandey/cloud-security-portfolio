#!/usr/bin/env python3
"""Turn the inventory into a ranked migration and retirement plan.

Usage:
    migration_plan.py STANDARD APPS_JSON [--today YYYY-MM-DD]

For each app that still holds a secret or certificate, the target comes from where the workload
runs (target_by_hosting in the standard) and the wave from a risk score. Apps that are stale go
to a retire list, which disables first and deletes after the disable period. The plan only
recommends. Nothing here changes a tenant.
Exit code is 0 so the plan can be saved from a pipeline.
"""
import argparse
import sys

import workloadlib as wl

EFFORT = {
    "azure-functions": "small", "azure-app-service": "small", "azure-vm": "small", "aks": "medium",
    "github-actions": "small", "azure-devops": "small", "on-premises": "medium",
    "saas-vendor": "medium", "unknown": "discovery first",
}


def is_stale(app, std, today):
    last = app.get("lastSignIn")
    if last:
        return wl.days_between(today, wl.parse_day(last)) > std["stale"]["stale_days"]
    return wl.days_between(today, wl.parse_day(app["createdDateTime"])) > std["stale"]["never_signed_in_grace_days"]


def score_app(std, app, today):
    sc = std["migration"]["score"]
    total, why = sc["base"], []
    creds = wl.credential_summary(app, today)
    hp = wl.high_privilege(app, std)
    if hp:
        total += sc["high_privilege"]; why.append("high privilege")
    if any(c["left"] <= std["credentials"]["expiry_warn_days"] for c in creds):
        total += sc["expired_or_expiring"]; why.append("expired or expiring")
    limits = {"secret": std["credentials"]["max_secret_days"], "certificate": std["credentials"]["max_certificate_days"]}
    if any(c["type"] == "secret" and c["lifetime"] > limits["secret"] for c in creds):
        total += sc["secret_too_long"]; why.append("long secret")
    if not wl.active_owners(app):
        total += sc["no_active_owner"]; why.append("no owner")
    return total, why


def plan(std, apps, today):
    mig = std["migration"]
    move, retire = [], []
    for app in apps:
        if is_stale(app, std, today):
            last = app.get("lastSignIn") or "never"
            retire.append([app["displayName"], last, "disable now, delete after %d days" % mig["retire_disable_days"]])
            continue
        valid = [c for c in wl.credential_summary(app, today) if c["left"] >= 0]
        if not valid:
            continue  # nothing live to move (expired leftovers are a WI-01 clean-up, not a migration)
        host = app.get("hostedOn", "unknown")
        if all(c["type"] == "certificate" for c in valid) and host in ("saas-vendor", "on-premises"):
            continue  # already on the target form
        score, why = score_app(std, app, today)
        wave = 1 if score >= mig["wave1_min"] else 2 if score >= mig["wave2_min"] else 3
        move.append([wave, score, app["displayName"], host, std["target_by_hosting"][host], EFFORT.get(host, "small"), ", ".join(why) or "-"])
    move.sort(key=lambda r: (r[0], -r[1], r[2]))
    retire.sort()
    return move, retire


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("standard")
    ap.add_argument("apps")
    ap.add_argument("--today")
    args = ap.parse_args(argv)
    std = wl.load_json(args.standard)
    today = wl.today_or(args.today)
    apps = wl.load_json(args.apps)["apps"]
    move, retire = plan(std, apps, today)
    print(f"{len(apps)} app registration(s), clock {today}\n")
    print("MOVE OFF SECRETS")
    wl.print_table(["WAVE", "SCORE", "APP", "HOSTED ON", "TARGET", "EFFORT", "WHY"], move)
    print("\nRETIRE")
    wl.print_table(["APP", "LAST SIGN-IN", "ACTION"], retire)
    waves = {w: sum(1 for r in move if r[0] == w) for w in (1, 2, 3)}
    print(f"\n{len(move)} to move (wave 1: {waves[1]}, wave 2: {waves[2]}, wave 3: {waves[3]}), {len(retire)} to retire")
    return 0


if __name__ == "__main__":
    sys.exit(main())
