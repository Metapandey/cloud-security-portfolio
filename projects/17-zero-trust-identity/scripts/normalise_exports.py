#!/usr/bin/env python3
"""Turn raw Microsoft Graph exports into the file layout the project 17 checkers read.

Usage:
  normalise_exports.py RAW_DIR OUT_DIR

Reads (all optional, missing files are skipped):
  ca-policies.json  roles-active.json  roles-eligible.json  applications.json  graph-approles.json  signins.json
Writes:
  ca-policies.json  role-assignments.json  users.json  service-principals.json  signins-report-only.json

Account types are not stored in Entra, so they are taken from the user principal name prefix:
set ADMIN_PREFIX (default "admin.") and BREAKGLASS_PREFIX (default "breakglass"). Everything else
is "employee". Change the function account_type() if your naming differs.
Application permissions come from requiredResourceAccess entries of type Role, matched to the
Microsoft Graph app role names. Last sign-in is not in these endpoints and is left out.
"""
import json
import os
import sys

ADMIN_PREFIX = os.environ.get("ADMIN_PREFIX", "admin.")
BG_PREFIX = os.environ.get("BREAKGLASS_PREFIX", "breakglass")


def load(raw, name, default):
    path = os.path.join(raw, name)
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def account_type(upn):
    if upn.lower().startswith(BG_PREFIX):
        return "breakGlass"
    if upn.lower().startswith(ADMIN_PREFIX):
        return "admin"
    return "employee"


def auth_method(rec):
    methods = " ".join(d.get("authenticationMethod", "") for d in rec.get("authenticationDetails", [])).lower()
    if "fido" in methods:
        return "fido2"
    if "hello" in methods:
        return "windowsHello"
    return "other"


def roles(raw):
    out, users = [], {}
    for kind, name in (("active", "roles-active.json"), ("eligible", "roles-eligible.json")):
        for item in load(raw, name, []):
            principal = item.get("principal", {})
            upn = principal.get("userPrincipalName")
            if not upn:
                continue
            out.append({"principal": upn, "role": item["roleDefinition"]["displayName"], "assignmentType": kind,
                        "endDateTime": item.get("endDateTime")})
            users[upn] = {"upn": upn, "accountType": account_type(upn),
                          "onPremisesSyncEnabled": bool(principal.get("onPremisesSyncEnabled")),
                          "hasMailbox": bool(principal.get("mail"))}
    return out, list(users.values())


def apps(raw):
    names = {r["id"]: r["value"] for r in load(raw, "graph-approles.json", {}).get("appRoles", [])}
    out = []
    for a in load(raw, "applications.json", []):
        creds = [{"type": "secret", "startDate": c["startDateTime"][:10], "endDate": c["endDateTime"][:10]}
                 for c in a.get("passwordCredentials", [])]
        creds += [{"type": "certificate", "startDate": c["startDateTime"][:10], "endDate": c["endDateTime"][:10]}
                  for c in a.get("keyCredentials", [])]
        perms = [names.get(r["id"], r["id"]) for res in a.get("requiredResourceAccess", [])
                 for r in res.get("resourceAccess", []) if r.get("type") == "Role"]
        out.append({"name": a["displayName"], "appId": a["appId"], "type": "application",
                    "owners": len(a.get("owners", [])), "credentials": creds, "applicationPermissions": perms})
    return out


def signins(raw):
    out = []
    for rec in load(raw, "signins.json", []):
        cap = rec.get("appliedConditionalAccessPolicies") or rec.get("conditionalAccessPolicies") or []
        if not any(p.get("result", "").startswith("reportOnly") for p in cap):
            continue
        upn = rec["userPrincipalName"]
        out.append({"id": rec["id"], "createdDateTime": rec["createdDateTime"], "userPrincipalName": upn,
                    "accountType": account_type(upn), "appDisplayName": rec.get("appDisplayName", ""),
                    "clientAppUsed": rec.get("clientAppUsed", ""),
                    "deviceCompliant": bool(rec.get("deviceDetail", {}).get("isCompliant")),
                    "authMethod": auth_method(rec), "riskLevelDuringSignIn": rec.get("riskLevelDuringSignIn", "none"),
                    "conditionalAccessPolicies": [{"displayName": p["displayName"], "result": p["result"]} for p in cap]})
    return out


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    raw, out_dir = argv[1], argv[2]
    os.makedirs(out_dir, exist_ok=True)
    role_rows, user_rows = roles(raw)
    files = {"ca-policies.json": load(raw, "ca-policies.json", []), "role-assignments.json": role_rows,
             "users.json": user_rows, "service-principals.json": apps(raw), "signins-report-only.json": signins(raw)}
    for name, data in files.items():
        with open(os.path.join(out_dir, name), "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)
        print(f"{name}: {len(data)} records")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
