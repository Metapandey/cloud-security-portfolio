# 2. Prepare the admin accounts and the break-glass accounts

Goal: a role should only ever be held by a dedicated account that can use a phishing-resistant sign-in, and two emergency accounts that work when everything else fails.

## Admin accounts

1. One cloud-only account per administrator, named with the prefix in `config/catalog.json` (`admin.` in the example). No mailbox, no productivity licence, not synced from on-premises.
2. Register a phishing-resistant method on each: a FIDO2 security key, Windows Hello for Business or a certificate. Keep one backup key per person.
3. Put the accounts in one group. Use that group to scope the admin Conditional Access policy from project 18 (`CA-18-03`).
4. Export the account list in the format of `data/admin-accounts.sample.json` and run:

   ```bash
   python3 scripts/pim_audit.py ...   # PA-07 and PA-08 list accounts that are not ready
   ```

## Break-glass accounts

1. Two cloud-only accounts, named with the break-glass prefix, long random passwords split between two people, a FIDO2 key each stored in separate safes.
2. Permanent active Global Administrator, the one place a standing assignment is expected.
3. Excluded from every Conditional Access policy (see project 18, runbook 2) and covered by an alert on any sign-in (`queries/breakglass-use.kql`).
4. Test each account every 90 days and record it with `templates/emergency-access-test.md`. `PA-09` fails when a test is overdue or an account has never signed in.

## Done when

- Every administrator has a dedicated account with a phishing-resistant method
- `pim_audit.py` shows no `PA-07`, `PA-08` or `PA-09` finding
