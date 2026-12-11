#!/usr/bin/env python3
"""Audit an enterprise application inventory against the sign-in standard.

Usage:
  app_audit.py STANDARD APPS [--today YYYY-MM-DD]

Checks AP-01 to AP-12. Exit code 1 when anything is found, 0 when clean.
Standard library only. Reads an export, calls nothing.
"""
import argparse
import re
import sys

import ssolib as L


def audit(std, apps, today):
    out = []
    for a in apps:
        who = a["name"]
        proto = a["protocol"]
        sens = a.get("sensitive", False)

        # AP-01 anyone in the tenant can sign in
        if std["assignment_required"] and not a["assignmentRequired"]:
            out.append(L.finding("AP-01", "HIGH" if sens else "MEDIUM", who,
                                 "user assignment is not required, so every user in the tenant can sign in"))

        # AP-02 SAML signing certificate expired or close to it
        if proto == "saml" and a.get("samlSigning"):
            left = L.days_between(L.parse_day(a["samlSigning"]["expires"]), today)
            if left < 0:
                out.append(L.finding("AP-02", "CRITICAL", who, f"SAML signing certificate expired {-left} days ago, sign-in is failing"))
            elif left <= std["saml"]["certificate_warn_days"]:
                out.append(L.finding("AP-02", "MEDIUM", who, f"SAML signing certificate expires in {left} days, standard warns at {std['saml']['certificate_warn_days']}"))

        # AP-03 nobody is told when the certificate expires
        if proto == "saml" and len(a["notificationEmails"]) < std["saml"]["notification_emails_min"]:
            out.append(L.finding("AP-03", "MEDIUM", who, "no notification email for certificate expiry"))

        # AP-04 weak signing algorithm
        if proto == "saml" and a.get("samlSigning") and a["samlSigning"]["algorithm"] != std["saml"]["signing_algorithm"]:
            out.append(L.finding("AP-04", "HIGH", who, f"SAML signs with {a['samlSigning']['algorithm']}, standard {std['saml']['signing_algorithm']}"))

        # AP-05 redirect URI rules
        for uri in a.get("redirectUris", []):
            local = re.match(r"^http://(localhost|127\.0\.0\.1)(:\d+)?(/|$)", uri)
            if "*" in uri and not std["oidc"]["allow_wildcard_redirect"]:
                out.append(L.finding("AP-05", "HIGH", who, f"wildcard redirect URI {uri}"))
            elif uri.startswith("http://") and local:
                out.append(L.finding("AP-05", "LOW", who, f"localhost redirect URI {uri} on a production registration"))
            elif uri.startswith("http://") and std["oidc"]["https_only"]:
                out.append(L.finding("AP-05", "HIGH", who, f"redirect URI {uri} is not https"))

        # AP-06 implicit grant
        if a.get("implicitGrant") and not std["oidc"]["allow_implicit_grant"]:
            out.append(L.finding("AP-06", "HIGH" if sens else "MEDIUM", who, "implicit grant is enabled, use the authorization code flow with PKCE"))

        # AP-07 client secrets
        for c in a.get("credentials", []):
            if c["type"] != "secret":
                continue
            left = L.days_between(L.parse_day(c["expires"]), today)
            if left < 0:
                out.append(L.finding("AP-07", "HIGH", who, f"client secret expired {-left} days ago"))
            elif left <= std["oidc"]["secret_warn_days"]:
                out.append(L.finding("AP-07", "MEDIUM", who, f"client secret expires in {left} days"))
            if c["lifetimeDays"] > std["oidc"]["secret_max_days"]:
                out.append(L.finding("AP-07", "MEDIUM", who, f"client secret lifetime {c['lifetimeDays']} days, standard {std['oidc']['secret_max_days']}. Prefer a certificate or federated credential"))

        # AP-08 owners
        if len(a["owners"]) < std["owners_min"]:
            n = len(a["owners"])
            out.append(L.finding("AP-08", "HIGH" if n == 0 else "MEDIUM", who, f"{n} owner(s), standard {std['owners_min']}"))

        # AP-09 users assigned one by one
        if a["directAssignments"] > std["direct_assignments_max"]:
            out.append(L.finding("AP-09", "LOW", who, f"{a['directAssignments']} users assigned directly, use a group (limit {std['direct_assignments_max']})"))

        # AP-10 Conditional Access coverage
        if std["conditional_access_required"] and a["caPolicies"] == 0:
            out.append(L.finding("AP-10", "HIGH" if sens else "MEDIUM", who, "no Conditional Access policy applies to this application"))

        # AP-11 legacy sign-in
        if proto in std["protocols"]["legacy_needs_exception"]:
            if a.get("supportsModern"):
                out.append(L.finding("AP-11", "MEDIUM", who, f"{proto} based sign-in, but the application supports SAML or OIDC"))
            elif not a.get("exception"):
                out.append(L.finding("AP-11", "LOW", who, f"{proto} based sign-in with no recorded exception"))

        # AP-12 stale application
        idle = L.days_between(today, L.parse_day(a["lastSignIn"]))
        if idle > std["stale_days"]:
            out.append(L.finding("AP-12", "LOW", who, f"no sign-in for {idle} days, standard {std['stale_days']}. Candidate for removal"))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("standard")
    p.add_argument("apps")
    p.add_argument("--today")
    args = p.parse_args()
    data = L.load_json(args.apps)
    findings = audit(L.load_json(args.standard), data["apps"], L.today_or(args.today))
    sys.exit(L.report(findings))


if __name__ == "__main__":
    main()
