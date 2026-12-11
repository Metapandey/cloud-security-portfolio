# 4. B2B guest governance

Goal: outside people reach only the applications named for their organisation, with the same Conditional Access as staff.

1. Export the guest settings and cross-tenant policy into the shape of `data/cross-tenant.sample.json` and run the audit. Keep the output as the "before" record.

   ```bash
   python3 scripts/b2b_audit.py config/sso-standard.json exports/cross-tenant.json
   ```

2. List the guest domains (GB-08). For each one decide: partner (write a policy), remove (the guests are cleaned up with project 20) or exception.
3. Put each partner in `params.json` with the tenant ID, the application keys it may reach and whether you trust its MFA. Trusting a partner's MFA is a business decision: do it only for partners whose own Conditional Access you have seen.
4. Render. The tenant files set the guest role to restricted, limit who can invite, and create one partner policy for each organisation with named applications only.
5. Apply guest Conditional Access (GB-05) and terms of use (GB-06) for every application a guest uses. Test with a guest from a partner tenant.
6. Only when every active guest domain has a partner policy, render with `--block-default-inbound` and apply that one file. Blocking the default first locks out every partner that has no policy.
7. Run `queries/guest-sign-ins-by-application.kql` for a week after the change. Anything that fails with a cross-tenant block is a partner you missed.

## Done when

- `b2b_audit.py` shows no GB-01, GB-02, GB-03 or GB-05 finding
- every guest domain with sign-ins has a partner policy or a recorded decision
