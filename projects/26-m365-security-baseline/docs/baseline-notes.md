# Notes and gotchas

Things that go wrong with Microsoft 365 baselines. Confirm each one in your own tenant.

- **Names change.** Admin modules and Graph rename properties. The collector and the apply script were written from documentation and not run. Fix names in a lab first.
- **Defaults move.** Microsoft changes tenant defaults over time, for example around SMTP AUTH and consent. A control that passed last year can fail after a default change, so run the check every month.
- **Exchange changes take time.** Some Exchange Online settings take up to an hour to show up. Wait before you decide a change failed.
- **Anyone links.** Turning off Anyone links does not remove links that already exist. Run Q-02 and use the site and link reports to find them.
- **Sharing is set at three levels.** The tenant setting is the ceiling. A site can be stricter, and OneDrive has its own setting. SPO-08 checks that OneDrive is not wider than SharePoint.
- **Unmanaged device control needs two parts.** `ConditionalAccessPolicy AllowLimitedAccess` only works with a Conditional Access policy that uses app enforced restrictions. Without it the setting does nothing. SPO-10 checks the SharePoint side only.
- **Teams federation has no stable list.** The collector reads the allow list property from the Teams module. Treat TEAMS-01 as needs-confirming in your first run.
- **DMARC comes from DNS.** The collector looks up public DNS. Split DNS or a failed lookup shows as missing, so check each domain by hand before you change a policy.
- **Preset policies need a licence.** EXO-07 needs Defender for Office 365. Without it, record an exception with a review date rather than removing the control.
- **Alert policies differ by plan.** AUD-03 names three alert policies. A few depend on the licence, so replace one with an equivalent if your plan does not include it.
- **Security defaults and Conditional Access do not mix.** If you use Conditional Access, turn security defaults off, and make sure DEF-01 is met by the policy. The collector approximates the policy check, so confirm DEF-01 by hand.
- **Some inputs cannot be read.** Audit retention and the diagnostic setting are passed to the collector. If you do not pass them, AUD-04 and AUD-05 are NOT CHECKED, never PASS.
- **An exception is not a pass.** An EXCEPTION still counts as open risk in the score. That is on purpose.
- **Protect the export.** It lists real domains, rule names and mailbox names on a real tenant. Keep it out of repositories.
