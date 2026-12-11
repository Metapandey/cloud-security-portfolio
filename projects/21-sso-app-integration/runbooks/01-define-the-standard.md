# 1. Define the standard and choose the protocol

Goal: one written rule set for how an application signs people in, so each onboarding is a check against it and not a negotiation.

1. Read `config/sso-standard.json` with the application owners and the security lead. Change the numbers (secret lifetime, stale days, owner count) to what the business will accept. Every number is read by the audit, the planner and the renderer.
2. Choose the protocol for each application with this order:
   - **OIDC** when the application is new or the vendor supports it. Tokens are short lived and there is no signing certificate to rotate.
   - **SAML** when the application only offers SAML. Plan the certificate rotation on day one.
   - **Password based or linked** only with a written exception, a named owner and a review date. Record it in the application record (`templates/app-onboarding-record.md`) and set `exception` in the inventory.
   - **WS-Federation** has no equivalent for custom applications. The application moves to SAML or OIDC, or it stays on AD FS until it does (runbook 5).
3. Decide who owns what. Each application needs two owners (a business owner and a technical owner), a group for access and a Conditional Access policy that applies to it (projects 17 and 18).
4. Decide the guest rule: which partner organisations, which applications, who sponsors them (runbook 4).
5. Run `python3 -m json.tool config/sso-standard.json > /dev/null` to check the file, and commit it. Changes to the standard go through a pull request.

## Done when

- every application in scope has an owner pair, a protocol decision and a group
- the legacy sign-in exceptions are listed with a review date
