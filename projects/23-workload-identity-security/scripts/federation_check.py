#!/usr/bin/env python3
"""Check federated identity credentials against the standard.

Usage:
    federation_check.py STANDARD APPS_JSON [--today YYYY-MM-DD]

Checks:
    FC-01 subject holds a wildcard, is empty, or does not match the expected pattern for the issuer
    FC-02 issuer is not on the allowed list
    FC-03 audience is not the Entra token exchange audience
    FC-04 GitHub subject is a pull request or a whole repository, which any contributor can reach
    FC-05 the app still holds a valid secret next to a federated credential. Remove it after cutover
Exit code 1 when there are findings.
"""
import argparse
import re
import sys

import workloadlib as wl

GITHUB_ISSUER = "https://token.actions.githubusercontent.com"


def check(std, apps, today):
    fed = std["federation"]
    pattern = re.compile(fed["github_subject_pattern"])
    out = []
    count = 0
    for app in apps:
        for fc in app.get("federatedCredentials", []):
            count += 1
            target = f"{app['displayName']} / {fc['name']}"
            subject, issuer = fc.get("subject", ""), fc.get("issuer", "")
            if issuer not in fed["allowed_issuers"]:
                out.append(wl.finding("FC-02", "HIGH", target, f"issuer {issuer} is not on the allowed list"))
            if fc.get("audiences") != [fed["audience"]]:
                out.append(wl.finding("FC-03", "MEDIUM", target, f"audiences {fc.get('audiences')}, standard [{fed['audience']}]"))
            if not subject or "*" in subject:
                out.append(wl.finding("FC-01", "HIGH", target, f"subject '{subject}' is empty or holds a wildcard, so more workloads than intended can get a token"))
            elif issuer == GITHUB_ISSUER:
                if ":pull_request" in subject or re.fullmatch(r"repo:[^:]+/[^:]+", subject):
                    out.append(wl.finding("FC-04", "HIGH", target, f"subject '{subject}' is a pull request or a whole repository. Pin it to an environment or a protected branch"))
                elif not pattern.match(subject):
                    out.append(wl.finding("FC-01", "MEDIUM", target, f"subject '{subject}' does not match the expected GitHub pattern"))
        has_fed = bool(app.get("federatedCredentials"))
        valid_secret = [c for c in wl.credential_summary(app, today) if c["type"] == "secret" and c["left"] >= 0]
        if has_fed and valid_secret:
            out.append(wl.finding("FC-05", "MEDIUM", app["displayName"], "valid secret still present next to a federated credential"))
    return out, count


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("standard")
    ap.add_argument("apps")
    ap.add_argument("--today")
    args = ap.parse_args(argv)
    std = wl.load_json(args.standard)
    today = wl.today_or(args.today)
    apps = wl.load_json(args.apps)["apps"]
    findings, count = check(std, apps, today)
    print(f"{count} federated credential(s) read from {args.apps}")
    return wl.report(findings)


if __name__ == "__main__":
    sys.exit(main())
