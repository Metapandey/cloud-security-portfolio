#!/usr/bin/env python3
"""Audit a Google Cloud project IAM policy and its service account keys.

Usage:
  gcp_iam_audit.py POLICY.json SERVICE_ACCOUNTS.json BASELINE.json [--today YYYY-MM-DD]

POLICY.json is the output of: gcloud projects get-iam-policy PROJECT --format=json
SERVICE_ACCOUNTS.json is a list of {email, disabled, keys: [{keyType, validAfterTime}]},
written by scripts/collect-gcp-exports.sh.

Checks
  IAM-01  Owner or Editor granted to a member that is not on the allow list
  IAM-02  Public member (allUsers or allAuthenticatedUsers) in any binding
  IAM-03  User, group or domain outside the allowed domains
  IAM-04  Role granted to a single user instead of a group
  IAM-05  High risk role held by more members than the baseline allows
  IAM-06  Default compute or App Engine service account holds Editor
  IAM-07  Service account has user-managed keys when the baseline forbids them
  IAM-08  User-managed key older than the allowed age

Exit code 0 when clean, 1 when any finding is reported, 2 on bad usage.
Pass --today to fix the clock so the output repeats.
"""
import argparse
import re
import sys

from gcplib import finding, load_json, print_findings, severity_counts, sort_findings, today_or, parse_day

DEFAULT_SA = re.compile(r"^serviceAccount:(\d+-compute@developer|[a-z0-9-]+@appspot)\.gserviceaccount\.com$")


def member_domain(member):
    kind, _, rest = member.partition(":")
    if kind in ("user", "group") and "@" in rest:
        return rest.split("@", 1)[1].lower()
    if kind == "domain":
        return rest.lower()
    return None


def audit_policy(policy, base):
    cfg = base["iam"]
    out = []
    allowed_owners = set(cfg["allowedOwnerMembers"])
    allowed_domains = {d.lower() for d in cfg["allowedDomains"]}
    members_by_role = {}

    for binding in policy.get("bindings", []):
        role = binding["role"]
        for member in binding.get("members", []):
            members_by_role.setdefault(role, set()).add(member)
            if member in cfg["publicMembers"]:
                out.append(finding("IAM-02", "CRITICAL", member, f"holds {role}", "Remove the public binding. Share with a named group or a signed URL."))
                continue
            if role == "roles/owner" and member not in allowed_owners:
                out.append(finding("IAM-01", "HIGH", member, "holds roles/owner", "Replace with a narrower role. Keep Owner for the break-glass group only."))
            if role == "roles/editor":
                if DEFAULT_SA.match(member):
                    out.append(finding("IAM-06", "HIGH", member, "default service account holds roles/editor", "Create a dedicated service account and remove Editor from the default one."))
                else:
                    out.append(finding("IAM-01", "MEDIUM", member, "holds roles/editor", "Replace with the specific roles the member needs."))
            domain = member_domain(member)
            if domain and domain not in allowed_domains:
                out.append(finding("IAM-03", "HIGH", member, f"domain {domain} is not on the allow list, role {role}", "Remove, or move the person into your own directory as a guest group member."))
            if member.startswith("user:") and role != "roles/viewer":
                out.append(finding("IAM-04", "LOW", member, f"direct user grant of {role}", "Grant the role to a group and add the person to it."))

    for role in cfg["highRiskRoles"]:
        count = len(members_by_role.get(role, ()))
        if count > cfg["highRiskMaxMembers"]:
            out.append(finding("IAM-05", "MEDIUM", role, f"{count} members, baseline allows {cfg['highRiskMaxMembers']}", "Cut the list, use PAM or time-bound conditions for the rest."))
    return out


def audit_keys(accounts, base, today):
    cfg = base["iam"]
    out = []
    for account in accounts:
        keys = [k for k in account.get("keys", []) if k.get("keyType") == "USER_MANAGED"]
        if keys and not cfg["serviceAccountKeysAllowed"]:
            out.append(finding("IAM-07", "HIGH", account["email"], f"{len(keys)} user-managed key(s)", "Move to attached service accounts or workload identity federation, then delete the key."))
        for key in keys:
            age = (today - parse_day(key["validAfterTime"])).days
            if age > cfg["maxKeyAgeDays"]:
                out.append(finding("IAM-08", "HIGH", account["email"], f"key is {age} days old, limit {cfg['maxKeyAgeDays']}", "Delete the key. If it must stay, rotate it now and set an expiry."))
    return out


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("policy")
    parser.add_argument("accounts")
    parser.add_argument("baseline")
    parser.add_argument("--today", help="fix the clock, format YYYY-MM-DD")
    args = parser.parse_args(argv)

    base = load_json(args.baseline)
    findings = audit_policy(load_json(args.policy), base)
    findings += audit_keys(load_json(args.accounts), base, today_or(args.today))
    findings = sort_findings(findings)

    if not findings:
        print("OK: IAM policy and service account keys match the baseline")
        return 0
    print_findings(findings)
    print(f"\n{len(findings)} findings: {severity_counts(findings)}")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
