# 04. Break-glass accounts

Goal: a way back into the tenant if Conditional Access, MFA or federation fails, with nothing else depending on it.

## Design

- Two cloud-only accounts on the default `onmicrosoft.com` domain, not tied to a person.
- Permanent Global Administrator. This is the one deliberate permanent assignment in the tenant.
- Long random passwords, stored in two separate sealed locations held by different people. Use a FIDO2 key or certificate-based sign-in if your policy allows it, so the account is not reliant on a phone or one person.
- Members of the `ZT-BreakGlass` group. Every Conditional Access policy excludes that group, which Terraform does for you.
- No mailbox, no licence, no use for daily work.

## Alert

Create an alert rule from `queries/breakglass-signins.kql` with a threshold of 1 and send it to a channel that more than one person sees. A sign-in is an event to explain, even when it is a test.

## Test

Test sign-in every quarter, and after any change to Conditional Access, federation or MFA settings. Record it in `templates/breakglass-test-record.md`. After the test, change the password if anyone saw it.

## Check

`python3 scripts/ca_coverage.py` raises ZT-01 for any policy that can reach the accounts and does not exclude the group. `python3 scripts/privilege_check.py` raises ZT-17 when the number of accounts is not the planned number.

## Watch for

- Policies added later by someone who did not read this page. Make the exclusion part of the change record.
- Break-glass accounts that are excluded from a policy but not from a second policy that blocks. One miss is a lockout.
