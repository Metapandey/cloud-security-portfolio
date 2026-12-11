# 5. Migrate from AD FS

Goal: move each relying party to Entra ID in waves, with a way back for every one.

1. Export the relying party trusts, their claim rules and the last 30 days of sign-ins per application. Put them in the shape of `data/adfs-relying-parties.sample.json`. `queries/adfs-sign-ins-by-application.kql` gives the numbers when the AD FS sign-in log is sent to Log Analytics. Entra ID also has an AD FS application activity report that sorts applications by readiness. Use it next to this plan.
2. Run the plan:

   ```bash
   python3 scripts/adfs_plan.py config/sso-standard.json exports/relying-parties.json
   ```

3. Work the statuses:
   - **RETIRE**: ask the owner, record the answer, switch the trust off and keep the export for 90 days.
   - **READY**: wave 1 (pilot, small user count) then wave 2. Each note says where the claim rule goes in Entra ID.
   - **WORK**: the claim rule has no direct equivalent. Decide whether the application really needs the claim. If it does, load the value into a directory or extension attribute first.
   - **BLOCKED**: the application must change protocol. Ask the vendor or the owner for a date and leave it on AD FS until then.
4. For each application in a wave, use runbook 2 to create the Entra ID application, then fill in `templates/adfs-cutover-record.md`: old and new identifiers, claim mapping, pilot users, cutover time and rollback step.
5. Cutover is a change at the application: switch its SAML settings to the Entra ID metadata. **Do not delete the AD FS trust.** Keep it for two weeks. Rollback is switching the application back.
6. Watch the sign-in failure query for a day. After two quiet weeks, disable the trust, wait another two weeks, then remove it.
7. When the last trust is gone, decommission the farm (project 14 covers the servers).

## Done when

- the plan shows no READY row left, and every WORK and BLOCKED row has an owner and a date
- AD FS sign-ins are zero for 30 days
