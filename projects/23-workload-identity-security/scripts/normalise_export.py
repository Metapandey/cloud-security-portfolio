#!/usr/bin/env python3
"""Convert raw Microsoft Graph exports into the inventory format the audit scripts read.

Usage:
    normalise_export.py RAW_DIR OUT_JSON

RAW_DIR holds the files written by export-workload-identities.sh:
    applications.json        GET /applications with owners expanded
    signin-activity.json     GET /beta/reports/servicePrincipalSignInActivities
    federated.json           {application object id: federated credentials response}
    graph-app-roles.json     appRoles of the Microsoft Graph service principal, to turn role IDs into names

Where the app runs is not in Graph. Tag the app registration with host:<value> (for example
host:azure-vm, host:github-actions). An untagged app becomes hostedOn "unknown". Tag
multitenant-approved when a multi-tenant audience is accepted. Standard library only.
"""
import json
import os
import sys

GRAPH_APP_ID = "00000003-0000-0000-c000-000000000000"


def load(raw, name, default):
    path = os.path.join(raw, name)
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def last_sign_in(entry):
    """Latest lastSignInDateTime found anywhere in one activity record."""
    best = None

    def walk(node):
        nonlocal best
        if isinstance(node, dict):
            for key, val in node.items():
                if key == "lastSignInDateTime" and val and (best is None or val > best):
                    best = val
                else:
                    walk(val)

    walk(entry)
    return best[:10] if best else None


def normalise(raw):
    apps_raw = load(raw, "applications.json", {"value": []})["value"]
    activity = {e["appId"]: last_sign_in(e) for e in load(raw, "signin-activity.json", {"value": []})["value"]}
    federated = load(raw, "federated.json", {})
    names = {r["id"]: r["value"] for r in load(raw, "graph-app-roles.json", {"value": []})["value"]}
    apps = []
    for a in apps_raw:
        tags = a.get("tags", [])
        host = next((t.split(":", 1)[1] for t in tags if t.startswith("host:")), "unknown")
        creds = []
        for kind, key in (("secret", "passwordCredentials"), ("certificate", "keyCredentials")):
            for c in a.get(key, []):
                creds.append({"type": kind, "startDateTime": c["startDateTime"][:10], "endDateTime": c["endDateTime"][:10],
                              "hint": c.get("displayName") or c.get("keyId", "")[:8]})
        perms = []
        for rra in a.get("requiredResourceAccess", []):
            for acc in rra.get("resourceAccess", []):
                resource = "Microsoft Graph" if rra["resourceAppId"] == GRAPH_APP_ID else rra["resourceAppId"]
                kind = "Application" if acc["type"] == "Role" else "Delegated"
                perms.append({"resource": resource, "name": names.get(acc["id"], acc["id"]) if resource == "Microsoft Graph" else acc["id"], "type": kind})
        apps.append({
            "appId": a["appId"],
            "displayName": a["displayName"],
            "signInAudience": a.get("signInAudience", "AzureADMyOrg"),
            "multiTenantApproved": "multitenant-approved" in tags,
            "createdDateTime": a["createdDateTime"][:10],
            "hostedOn": host,
            "owners": [{"upn": o.get("userPrincipalName", o.get("id", "")), "accountEnabled": o.get("accountEnabled", True)} for o in a.get("owners", [])],
            "credentials": creds,
            "permissions": perms,
            "federatedCredentials": [{"name": f["name"], "issuer": f["issuer"], "subject": f["subject"], "audiences": f.get("audiences", [])}
                                     for f in federated.get(a["id"], {}).get("value", [])],
            "lastSignIn": activity.get(a["appId"]),
        })
    return {"_note": "Normalised from Microsoft Graph export", "apps": apps}


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    out = normalise(argv[1])
    with open(argv[2], "w", encoding="utf-8") as handle:
        json.dump(out, handle, indent=2)
    print(f"{len(out['apps'])} app registration(s) written to {argv[2]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
