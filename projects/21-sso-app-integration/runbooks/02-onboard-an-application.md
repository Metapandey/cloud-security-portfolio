# 2. Onboard an application (SAML or OIDC)

Goal: a new application signs people in with the standard settings, and only the people in its group can use it.

1. Fill in `templates/app-onboarding-record.md` with the vendor's values: entity ID, reply URLs or redirect URIs, logout URL and the attributes the application needs.
2. Add the request to `config/apps.example.json` (copy it to `apps.json`). Put group IDs in a copy of `config/params.example.json`.
3. Render. The renderer stops with a list of errors if the request breaks the standard (wildcard or http redirect, one owner, no group, no reply URL). Nothing is written until the list is empty.

   ```bash
   python3 scripts/render_apps.py config/sso-standard.json apps.json params.json --out build
   ./scripts/deploy-apps.sh build            # dry run, read every call
   ./scripts/deploy-apps.sh build --apply
   ```

   If a step fails, fix the cause and run the same command again. It continues after the last finished step.

4. SAML: download the federation metadata from the enterprise application and give it to the vendor. The certificate is created with a three year life. Put the expiry date in the record and in `runbooks/06`.
5. OIDC: the script creates the registration without any credential. A web application that needs one gets a certificate or a federated credential. Use a client secret only when nothing else works, and keep it to 180 days.
6. Test with one member of the group and one person outside it. The person outside the group must see an assignment error (AADSTS50105), not the application.
7. Check the Conditional Access policy that targets the application in report-only mode first, using the sign-in logs.
8. Run `queries/saml-oidc-sign-in-failures.kql` after the first day. A reply URL mismatch (50011) is the usual first fault.

## Done when

- one test user from the group signed in and one user outside it was refused
- `app_audit.py` shows no finding for the application
- the record names both owners and the certificate or secret expiry date
