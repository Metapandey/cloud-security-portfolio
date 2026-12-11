# Application sign-in notes and gotchas

Things that cost time in a lab. Check each one against your own tenant.

- **Identifier URIs.** New registrations can be limited to identifier URIs on a verified domain or in the `api://<app id>` form. A SAML entity ID such as a vendor URL may be refused. Test the rendered body on one lab application first.
- **Reply URL matching.** The reply URL the application sends must match one in Entra ID, including the trailing slash and the case. This is the most common first failure (AADSTS50011).
- **Assignment required.** With user assignment on, a user outside the group gets AADSTS50105. That is the intended result. Turn it off only for applications that are meant for everyone, and say so in the record.
- **Certificate dates.** A SAML signing certificate made through Graph can last up to three years. The notification email is the only warning anyone gets, so it must be a shared mailbox and not a person.
- **Client secrets.** A secret is a password the application keeps. It expires without warning in the application, which is why the audit looks 30 days ahead. A certificate or a federated credential removes the problem.
- **SCIM and matching.** Without a matching attribute, a cycle can create a second account for the same person. Fix the mapping before the first full run, not after.
- **Quarantine.** A provisioning job that fails too often is put in quarantine and stops. Read the reason before you restart it.
- **Guests and the default policy.** Blocking inbound B2B by default is correct but breaks every partner without a policy. Write the partner policies first.
- **WS-Federation.** Entra ID does not offer it for custom applications. Plan the application change early because it is the slowest part of an AD FS exit.
- **Claims.** Moving a claim rule is easy. Knowing whether the application still reads the claim is the hard part. Ask the owner before you rebuild a custom rule.
