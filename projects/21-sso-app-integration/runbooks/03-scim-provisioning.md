# 3. SCIM provisioning

Goal: accounts in the application are created, updated and disabled from the directory, so a leaver does not keep a local account.

1. The vendor supplies a SCIM base URL and a token. Put the token in an environment variable (the name goes in `scim.tokenEnv`). It is never written to a file by these scripts.
2. Render and deploy as in runbook 2. The script creates the provisioning job and stores the URL and token. **It does not start the job.**
3. In the portal, open Provisioning on the enterprise application and check the attribute mappings against the standard:
   - `userName` is the matching attribute
   - `externalId` is mapped to the object ID
   - `active` is mapped from `accountEnabled`
   - scope is "Sync only assigned users and groups"
4. Set the accidental deletion threshold. Run "Provision on demand" for one test user and read the result.
5. Start the job. Check the first cycle in `queries/scim-provisioning-failures.kql` and export the numbers into `data/scim-provisioning.sample.json` format for the check:

   ```bash
   python3 scripts/scim_check.py config/sso-standard.json exports/scim.json
   ```

6. Disable a test user and confirm `active` turns false in the application within one cycle (about 40 minutes).
7. Put the token expiry in the calendar. A job in quarantine is a fault: read the reason, fix it and restart. Never restart a quarantined job without reading the reason.

## Done when

- `scim_check.py` shows no SC-01 to SC-04 finding
- a disabled test user is disabled in the application
