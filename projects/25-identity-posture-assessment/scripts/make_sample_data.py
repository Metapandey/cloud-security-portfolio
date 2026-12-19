#!/usr/bin/env python3
"""Write the synthetic tenant export used by the project 25 tools.

Usage, from the project folder:
    make_sample_data.py [OUTPUT]        default OUTPUT is data/tenant-export.sample.json

Everything here is made up. The tenant is contoso.example, the tenant ID is all zeros and the
users, groups and domains are invented. The output is deterministic, so running this twice gives
the same file. Standard library only.
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

NOW = datetime(2026, 12, 14, 9, 0, tzinfo=timezone.utc)
DOMAIN = "contoso.example"


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def days_ago(n):
    return iso(NOW - timedelta(days=n))


def build():
    users = []
    # 8 named admins, two break-glass accounts, one helpdesk user who also holds a role
    admins = [
        # upn, dedicated, methods, registered
        (f"breakglass01@{DOMAIN}", True, ["fido2"], True),
        (f"breakglass02@{DOMAIN}", True, ["fido2"], True),
        (f"admin.dave@{DOMAIN}", True, ["fido2", "authenticatorApp"], True),
        (f"admin.ines@{DOMAIN}", True, ["windowsHello", "authenticatorApp"], True),
        (f"admin.omar@{DOMAIN}", True, ["authenticatorApp"], True),
        (f"priv.role.admin@{DOMAIN}", True, ["authenticatorApp"], True),
        (f"sec.lena@{DOMAIN}", True, ["authenticatorApp"], True),
        (f"sec.tariq@{DOMAIN}", True, ["authenticatorApp", "sms"], True),
        (f"exch.nina@{DOMAIN}", False, ["authenticatorApp"], True),
        (f"exch.carlos@{DOMAIN}", True, ["authenticatorApp"], True),
        (f"spo.hana@{DOMAIN}", True, ["authenticatorApp"], True),
        (f"helpdesk.sam@{DOMAIN}", False, [], False),
    ]
    for upn, dedicated, methods, reg in admins:
        users.append({"upn": upn, "userType": "member", "enabled": True, "dedicatedAdmin": dedicated,
                      "mfaRegistered": reg, "methods": methods, "lastSignIn": days_ago(1), "sponsor": None})

    # 66 ordinary members: 60 registered (6 of them SMS only), 6 not registered
    for i in range(1, 67):
        upn = f"user{i:02d}@{DOMAIN}"
        if i <= 6:
            reg, methods = False, []
        elif i <= 12:
            reg, methods = True, ["sms"]
        elif i <= 14:
            reg, methods = True, ["sms", "voice"]
        else:
            reg, methods = True, ["authenticatorApp"]
        users.append({"upn": upn, "userType": "member", "enabled": True, "dedicatedAdmin": False,
                      "mfaRegistered": reg, "methods": methods, "lastSignIn": days_ago(i % 9), "sponsor": None})

    # 14 guests: 3 stale (no sign-in for 90 days or more), 1 without a sponsor, 1 holds a role
    guest_rows = [
        ("partner.vendor@fabrikam.example", 120, "user05@" + DOMAIN, True, ["authenticatorApp"]),
        ("auditor.ext@litware.example", 15, "user07@" + DOMAIN, True, ["authenticatorApp"]),
        ("designer.a@adatum.example", 30, "user09@" + DOMAIN, True, ["authenticatorApp"]),
        ("designer.b@adatum.example", 200, "user09@" + DOMAIN, True, ["sms"]),
        ("legal.counsel@tailspin.example", 8, "user11@" + DOMAIN, True, ["authenticatorApp"]),
        ("consultant.1@woodgrove.example", 45, "user13@" + DOMAIN, True, ["authenticatorApp"]),
        ("consultant.2@woodgrove.example", 60, "user13@" + DOMAIN, False, []),
        ("supplier.1@northwind.example", 3, "user15@" + DOMAIN, True, ["authenticatorApp"]),
        ("supplier.2@northwind.example", 22, "user15@" + DOMAIN, True, ["authenticatorApp"]),
        ("contractor.1@proseware.example", 5, "user17@" + DOMAIN, True, ["authenticatorApp"]),
        ("contractor.2@proseware.example", 95, "user17@" + DOMAIN, True, ["authenticatorApp"]),
        ("analyst.ext@wingtip.example", 12, None, True, ["authenticatorApp"]),
        ("trainer.ext@fourthcoffee.example", 40, "user19@" + DOMAIN, True, ["authenticatorApp"]),
        ("bookkeeper.ext@lucerne.example", 26, "user21@" + DOMAIN, True, ["authenticatorApp"]),
    ]
    for upn, age, sponsor, reg, methods in guest_rows:
        users.append({"upn": upn, "userType": "guest", "enabled": True, "dedicatedAdmin": False,
                      "mfaRegistered": reg, "methods": methods, "lastSignIn": days_ago(age), "sponsor": sponsor})

    policies = [
        {"id": "CA001", "name": "CA001 Require MFA for all users", "state": "enabledForReportingButNotEnforced",
         "createdDateTime": days_ago(120), "reportOnlySince": days_ago(85),
         "users": {"include": ["All"], "excludeUsers": [f"breakglass01@{DOMAIN}", f"breakglass02@{DOMAIN}",
                                                         f"svc.legacy-scan@{DOMAIN}"],
                   "excludeGroups": ["grp-ca-exclusions-temp"]},
         "apps": ["All"], "clientAppTypes": ["browser", "mobileAppsAndDesktopClients"],
         "conditions": {}, "grant": {"operator": "OR", "builtIn": ["mfa"], "authStrength": None}},
        {"id": "CA002", "name": "CA002 Require MFA for administrators", "state": "enabled",
         "createdDateTime": days_ago(200), "reportOnlySince": None,
         "users": {"include": ["DirectoryRoles"], "excludeUsers": [f"breakglass01@{DOMAIN}", f"breakglass02@{DOMAIN}"],
                   "excludeGroups": []},
         "apps": ["All"], "clientAppTypes": ["all"],
         "conditions": {}, "grant": {"operator": "OR", "builtIn": ["mfa"], "authStrength": None}},
        {"id": "CA003", "name": "CA003 Block legacy authentication", "state": "enabled",
         "createdDateTime": days_ago(200), "reportOnlySince": None,
         "users": {"include": ["All"], "excludeUsers": [f"breakglass01@{DOMAIN}"], "excludeGroups": []},
         "apps": ["All"], "clientAppTypes": ["exchangeActiveSync", "other"],
         "conditions": {}, "grant": {"operator": "OR", "builtIn": ["block"], "authStrength": None}},
        {"id": "CA004", "name": "CA004 Require MFA for guests", "state": "enabled",
         "createdDateTime": days_ago(150), "reportOnlySince": None,
         "users": {"include": ["GuestsOrExternalUsers"], "excludeUsers": [], "excludeGroups": []},
         "apps": ["All"], "clientAppTypes": ["all"],
         "conditions": {}, "grant": {"operator": "OR", "builtIn": ["mfa"], "authStrength": None}},
        {"id": "CA005", "name": "CA005 Step up on medium and high sign-in risk", "state": "enabled",
         "createdDateTime": days_ago(90), "reportOnlySince": None,
         "users": {"include": ["All"], "excludeUsers": [f"breakglass01@{DOMAIN}", f"breakglass02@{DOMAIN}"],
                   "excludeGroups": []},
         "apps": ["All"], "clientAppTypes": ["all"],
         "conditions": {"signInRiskLevels": ["medium", "high"]},
         "grant": {"operator": "OR", "builtIn": ["mfa"], "authStrength": None}},
        {"id": "CA006", "name": "CA006 Require compliant device for Office 365", "state": "enabledForReportingButNotEnforced",
         "createdDateTime": days_ago(70), "reportOnlySince": days_ago(60),
         "users": {"include": ["All"], "excludeUsers": [f"breakglass01@{DOMAIN}", f"breakglass02@{DOMAIN}"],
                   "excludeGroups": []},
         "apps": ["Office365"], "clientAppTypes": ["all"],
         "conditions": {}, "grant": {"operator": "OR", "builtIn": ["compliantDevice"], "authStrength": None}},
        {"id": "CA007", "name": "CA007 Block unsupported device platforms", "state": "disabled",
         "createdDateTime": days_ago(300), "reportOnlySince": None,
         "users": {"include": ["All"], "excludeUsers": [], "excludeGroups": []},
         "apps": ["All"], "clientAppTypes": ["all"],
         "conditions": {}, "grant": {"operator": "OR", "builtIn": ["block"], "authStrength": None}},
    ]

    def role(name, principal, ptype, assignment, utype="member"):
        return {"role": name, "principal": principal, "principalType": ptype,
                "principalUserType": utype, "assignment": assignment}

    assignments = [
        role("Global Administrator", f"breakglass01@{DOMAIN}", "user", "permanent"),
        role("Global Administrator", f"breakglass02@{DOMAIN}", "user", "permanent"),
        role("Global Administrator", f"admin.dave@{DOMAIN}", "user", "permanent"),
        role("Global Administrator", f"admin.ines@{DOMAIN}", "user", "permanent"),
        role("Global Administrator", f"admin.omar@{DOMAIN}", "user", "eligible"),
        role("Global Administrator", "sp-automation-runner", "servicePrincipal", "permanent", utype=None),
        role("Privileged Role Administrator", f"priv.role.admin@{DOMAIN}", "user", "eligible"),
        role("Security Administrator", f"sec.lena@{DOMAIN}", "user", "eligible"),
        role("Security Administrator", f"sec.tariq@{DOMAIN}", "user", "permanent"),
        role("Exchange Administrator", f"exch.nina@{DOMAIN}", "user", "permanent"),
        role("Exchange Administrator", f"exch.carlos@{DOMAIN}", "user", "eligible"),
        role("SharePoint Administrator", f"spo.hana@{DOMAIN}", "user", "eligible"),
        role("User Administrator", f"helpdesk.sam@{DOMAIN}", "user", "permanent"),
        role("Conditional Access Administrator", f"admin.dave@{DOMAIN}", "user", "eligible"),
        role("Application Administrator", "partner.vendor@fabrikam.example", "user", "eligible", utype="guest"),
        role("Application Administrator", f"admin.ines@{DOMAIN}", "user", "eligible"),
        # not a privileged role in the standard, so it is ignored by the role checks
        role("Reports Reader", f"user03@{DOMAIN}", "user", "permanent"),
    ]

    def setting(name, mfa, just, approval, hours):
        return {"role": name, "requireMfa": mfa, "requireJustification": just,
                "requireApproval": approval, "maxActivationHours": hours}

    pim_settings = [
        setting("Global Administrator", True, True, True, 4),
        setting("Privileged Role Administrator", True, True, False, 8),
        setting("Security Administrator", True, True, False, 8),
        setting("Exchange Administrator", True, False, False, 12),
        setting("SharePoint Administrator", True, True, False, 8),
        setting("User Administrator", False, False, False, 24),
        setting("Conditional Access Administrator", True, True, False, 8),
        setting("Application Administrator", True, True, False, 8),
    ]

    access_reviews = [
        {"name": "Quarterly review of privileged roles", "scope": "privilegedRoles", "recurrenceDays": 90,
         "status": "active", "autoApply": False, "overdueInstances": 0, "lastCompleted": days_ago(40)},
        {"name": "Annual review of guest users", "scope": "guests", "recurrenceDays": 365,
         "status": "active", "autoApply": False, "overdueInstances": 2, "lastCompleted": days_ago(300)},
    ]

    return {
        "meta": {"tenantName": "Contoso (synthetic)", "tenantId": "00000000-0000-0000-0000-000000000000",
                 "collectedAt": iso(NOW), "collector": "make_sample_data.py (synthetic, not a real tenant)",
                 "schema": 1},
        "breakGlass": [f"breakglass01@{DOMAIN}", f"breakglass02@{DOMAIN}"],
        "monitoring": {"breakGlassSignInAlert": False},
        "users": users,
        "conditionalAccess": {"policies": policies},
        "roles": {"assignments": assignments, "pimSettings": pim_settings},
        "accessReviews": access_reviews,
        "externalCollaboration": {"guestInvitePolicy": "membersAndGuestInviters", "guestUserRole": "limited",
                                  "domainRestrictionMode": "none", "domains": []},
    }


def main():
    default = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "tenant-export.sample.json")
    out = sys.argv[1] if len(sys.argv) > 1 else default
    with open(out, "w", encoding="utf-8") as handle:
        json.dump(build(), handle, indent=2)
        handle.write("\n")
    print(f"wrote {os.path.normpath(out)}")


if __name__ == "__main__":
    main()
