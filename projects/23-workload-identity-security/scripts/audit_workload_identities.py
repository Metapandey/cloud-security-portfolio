#!/usr/bin/env python3
"""Audit app registrations and managed identities against the workload identity standard.

Usage:
    audit_workload_identities.py STANDARD APPS_JSON [--managed-identities MI_JSON] [--today YYYY-MM-DD]

Checks, apps:
    WI-01 expired credential still on the app
    WI-02 credential expires soon
    WI-03 credential lifetime longer than the standard
    WI-04 no active owner, or fewer than the standard
    WI-05 stale or never used
    WI-06 high privilege application permission
    WI-07 multi-tenant app with no recorded approval
    WI-08 secret on an app whose host supports managed identity or federation
    WI-09 too many credentials on one app
Checks, managed identities:
    MI-01 broad role at subscription or management group scope
    MI-02 orphan: no role assignment and no recent sign-in
Exit code 1 when there are findings, so it can gate a pipeline.
"""
import argparse
import sys

import workloadlib as wl

NO_SECRET_HOSTS = {"azure-functions", "azure-app-service", "azure-vm", "aks", "github-actions", "azure-devops"}


def audit_apps(std, apps, today):
    out = []
    cred = std["credentials"]
    stale = std["stale"]
    for app in apps:
        name = app["displayName"]
        hp = wl.high_privilege(app, std)
        creds = wl.credential_summary(app, today)
        valid = [c for c in creds if c["left"] >= 0]
        owners = app.get("owners", [])
        active = wl.active_owners(app)

        for c in creds:
            label = f"{c['type']} '{c['hint']}'"
            if c["left"] < 0:
                out.append(wl.finding("WI-01", "MEDIUM", name, f"{label} expired {-c['left']} days ago and is still on the app. Remove it"))
            elif c["left"] <= cred["expiry_warn_days"]:
                sev = "HIGH" if c["left"] <= cred["expiry_high_days"] else "MEDIUM"
                out.append(wl.finding("WI-02", sev, name, f"{label} expires in {c['left']} days"))
            limit = cred["max_secret_days"] if c["type"] == "secret" else cred["max_certificate_days"]
            if c["lifetime"] > limit:
                out.append(wl.finding("WI-03", "MEDIUM", name, f"{label} lives {c['lifetime']} days, standard {limit}"))

        if not active:
            why = "owner account is disabled" if owners else "no owner recorded"
            out.append(wl.finding("WI-04", "HIGH" if hp else "MEDIUM", name, f"no active owner ({why})" + (", app holds high privilege permissions" if hp else "")))
        elif len(active) < std["ownership"]["min_active_owners"]:
            out.append(wl.finding("WI-04", "LOW", name, f"{len(active)} active owner, standard {std['ownership']['min_active_owners']}"))

        last = app.get("lastSignIn")
        age = None
        if last:
            age = wl.days_between(today, wl.parse_day(last))
            is_stale = age > stale["stale_days"]
            note = f"last sign-in {age} days ago"
        else:
            created_age = wl.days_between(today, wl.parse_day(app["createdDateTime"]))
            is_stale = created_age > stale["never_signed_in_grace_days"]
            note = f"never signed in, created {created_age} days ago"
        if is_stale:
            sev = "HIGH" if (hp or valid) else "MEDIUM"
            extra = "high privilege" if hp else ("valid credential" if valid else "no valid credential")
            out.append(wl.finding("WI-05", sev, name, f"{note}, {extra}. Disable, then delete"))

        if hp:
            out.append(wl.finding("WI-06", "HIGH", name, "application permissions: " + ", ".join(hp)))

        if app.get("signInAudience") != "AzureADMyOrg" and not app.get("multiTenantApproved"):
            out.append(wl.finding("WI-07", "MEDIUM", name, f"sign-in audience {app['signInAudience']} with no recorded approval"))

        secrets = [c for c in valid if c["type"] == "secret"]
        if secrets and app.get("hostedOn") in NO_SECRET_HOSTS:
            out.append(wl.finding("WI-08", "MEDIUM", name, f"{len(secrets)} secret(s) on an app hosted on {app['hostedOn']}. Target: {std['target_by_hosting'][app['hostedOn']]}"))

        if len(app.get("credentials", [])) > cred["max_credentials_per_app"]:
            out.append(wl.finding("WI-09", "LOW", name, f"{len(app['credentials'])} credentials, standard {cred['max_credentials_per_app']}"))
    return out


def audit_identities(std, identities, today):
    out = []
    mi = std["managed_identities"]
    for ident in identities:
        name = ident["name"]
        for ra in ident.get("roleAssignments", []):
            if ra["role"] in mi["broad_roles"] and ra["scopeLevel"] in mi["broad_scope_levels"]:
                out.append(wl.finding("MI-01", "HIGH", name, f"{ra['role']} at {ra['scopeLevel']} scope. Use a narrower role on a resource group or resource"))
        age = wl.days_between(today, wl.parse_day(ident["lastSignIn"])) if ident.get("lastSignIn") else None
        if not ident.get("roleAssignments") and (age is None or age > mi["orphan_days"]):
            out.append(wl.finding("MI-02", "LOW", name, "no role assignment and no sign-in in the last %d days. Delete it" % mi["orphan_days"]))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("standard")
    ap.add_argument("apps")
    ap.add_argument("--managed-identities")
    ap.add_argument("--today")
    args = ap.parse_args(argv)
    std = wl.load_json(args.standard)
    today = wl.today_or(args.today)
    apps = wl.load_json(args.apps)["apps"]
    findings = audit_apps(std, apps, today)
    print(f"{len(apps)} app registration(s) read from {args.apps}, clock {today}")
    if args.managed_identities:
        idents = wl.load_json(args.managed_identities)["identities"]
        print(f"{len(idents)} managed identit(ies) read from {args.managed_identities}")
        findings += audit_identities(std, idents, today)
    return wl.report(findings)


if __name__ == "__main__":
    sys.exit(main())
