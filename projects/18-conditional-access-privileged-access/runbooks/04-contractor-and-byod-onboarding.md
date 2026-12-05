# 4. Contractor and BYOD onboarding

Goal: contractors on personal devices can do their work without receiving a copy of the data, and the account ends when the contract does.

## The access model

| Contractor device | Browser | Desktop and mobile apps |
|---|---|---|
| Managed and compliant | Full access with MFA | Full access |
| Personal (BYOD) | Limited session with MFA (`CA-18-04`), no download, print or sync | Only with app protection (`CA-18-05`), otherwise blocked |
| No MFA method yet | Blocked until a method is registered | Blocked |

## Steps

1. Sponsor requests the account using `templates/contractor-onboarding-record.md`: sponsor, end date, apps, device type.
2. Create the account, add it to the contractors group, issue a Temporary Access Pass and register an MFA method.
3. Confirm the session limit works: the contractor opens SharePoint in a browser and cannot download or sync. This needs the SharePoint and Exchange session restrictions to be set in those services.
4. If the contractor needs desktop or mobile apps on a personal device, enrol the app protection policy for those apps.
5. Check the list weekly:

   ```bash
   python3 scripts/contractor_check.py exports/contractors.json config/baseline.json
   ```

6. At the end date the sponsor confirms, the account is disabled, and removed after the retention period.

## Done when

- `contractor_check.py` shows no `CT-03` and no `CT-05`
- Every contractor has a sponsor, an end date and an MFA method
