# 3. Self-remediation readiness

Goal: every user in a ring can clear their own risk, so a policy asks for MFA or a password change and does not lock them out.

1. Export the authentication methods registration report into the shape of `data/auth-methods.sample.json`.
2. Run the check:

   ```bash
   python3 scripts/readiness_check.py config/risk-standard.json exports/auth-methods.json
   ```

3. Fix by finding:
   - `RD-01`: no MFA method. Send the user the registration link, or issue a Temporary Access Pass and register with them. Do not enforce the ring until the list is empty.
   - `RD-02`: synced users and password writeback off. Turn writeback on and test with a pilot user before ring 1.
   - `RD-03`: no SSPR registration. Run a registration campaign for the ring.
   - `RD-04`: admins on SMS or voice only. Move them to the authenticator app or a security key.
4. Re-run until the ring has no `RD-01` or `RD-02` finding and coverage meets the standard.

Done when the ring passes. Users who cannot register (no phone, shared accounts) are listed with an owner and an exception date.
