# 6. Certificates, secrets and the weekly run

Goal: no sign-in outage from an expired certificate or secret, and drift is found within a week.

## Weekly

1. Export the application inventory (enterprise applications, their credentials, owners, assignments and Conditional Access coverage) into the shape of `data/apps.sample.json`.
2. Run the audit and open a ticket for every new CRITICAL or HIGH finding:

   ```bash
   python3 scripts/app_audit.py config/sso-standard.json exports/apps.json
   ```

3. Run `scim_check.py` and `b2b_audit.py` the same way.
4. Read `queries/saml-oidc-sign-in-failures.kql` and `queries/service-principal-secret-failures.kql`. A failure code the audit did not predict means a check is missing.
5. Read `queries/app-configuration-changes.kql` for changes made outside the process.

## Rotating a SAML certificate

1. At 60 days, create the new certificate but do not make it active. Send the new metadata to the vendor.
2. On the agreed date, the vendor uploads it. Make it active in Entra ID in the same window. Sign in with a test user at once.
3. Remove the old certificate after one week. Record both dates in `templates/certificate-rotation-record.md`.

## Rotating a client secret

Prefer to replace the secret with a certificate or a federated credential. If a secret stays, create the new one, deploy it to the application, confirm sign-ins, then delete the old one. Never edit the secret in place.

## Done when

- the weekly run takes under an hour and no finding has been open without an owner for more than a month
