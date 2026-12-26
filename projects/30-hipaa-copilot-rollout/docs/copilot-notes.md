# Notes and gotchas

Things that go wrong when Copilot meets patient data. Each point marked (docs) was checked against Microsoft documentation in December 2026. Confirm all of them in your own tenant, because this area changes often.

- **Copilot opens nothing new, it finds everything old.** It works with the rights of the person who asks (docs). A folder shared with everyone three years ago is now one question away. Clean up first (GOV-03).
- **Two layers keep labelled PHI out.** Rule CR-1 tells Copilot to leave items with the label alone. The label also encrypts and gives staff no EXTRACT right, and Copilot needs both VIEW and EXTRACT to use encrypted content (docs). Cases C-04 to C-06 show each layer alone and neither.
- **The person who applied the encryption keeps EXTRACT.** The owner of a file can still get it from Copilot (docs). Rule CR-1 is what covers the owner.
- **A blocked file can still show up as a citation.** The name of the file may appear even though its content is not used (docs). Keep patient names out of file names.
- **DLP for Copilot reads labels on files and patterns in prompts.** It does not look for a record number inside an unlabelled file (docs). This is case C-19, and it is why auto-labeling and default labels matter so much.
- **Files uploaded into a prompt are not scanned** (docs). This is case C-20. Cover it with training and with device rules.
- **Two conditions, two rules.** One rule cannot hold both a label and a sensitive information type (docs).
- **Old mail and calendar invites are outside CR-1.** Mail counts from 1 January 2025 on, and invites are not supported (docs).
- **Web search is outside the agreement.** Microsoft states that HIPAA compliance does not apply to the search queries that Copilot generates (docs). The standard turns web search off for PHI users and adds CR-3 as a second net.
- **Retention changed.** From 15 January 2027 the older combined policy for Teams chats and Copilot covers only Teams, also for conversations kept earlier (docs). Create a policy for the Copilot location before that date (AUD-04).
- **Six years is a decision.** HIPAA asks for six years for required documentation. If that covers audit records and prompts in your case is a question for legal. The standard takes the careful answer. Audit records kept longer than a year need an extra licence.
- **Keeping prompts has a cost.** A kept conversation is also something a lawsuit can ask for. Agree the period with legal, not only with security.
- **Changes take time.** An edit to a Copilot rule can take up to four hours to show (docs). Wait before you call a case failed.
- **Report-only is not protection.** DEV-01 fails while the device rule only reports. It also looks at the state of the rule and not at who is in the group, so check the group of each ring by hand.
- **Preview features move.** CR-2 and CR-4 were marked as preview or as rolling out when this was written. Check your tenant before you promise them to anyone.
- **Licences.** The label condition and the web search action for Copilot need E5 or an equal licence (docs).

## The custom types

| Type | Pattern | Supporting words |
|---|---|---|
| Contoso medical record number | `MRN-` and 8 digits | patient, chart, medical record, diagnosis |
| Contoso health plan member number | `HPM-` and 9 digits | member, insurance, claim, plan |
| Contoso encounter number | `ENC-` and 10 digits | visit, encounter, admission, appointment |

The formats are invented. Put the real formats of your organisation in a private copy.

## Pages this kit was checked against

- [DLP for Microsoft 365 Copilot](https://learn.microsoft.com/purview/dlp-microsoft365-copilot-location-learn-about)
- [New-DlpCompliancePolicy, example 4](https://learn.microsoft.com/powershell/module/exchangepowershell/new-dlpcompliancepolicy)
- [Labels, encryption and Copilot](https://learn.microsoft.com/purview/ai-m365-copilot-considerations)
- [Web search in Copilot](https://learn.microsoft.com/copilot/plan/manage-public-web-access)
- [Retention for Copilot](https://learn.microsoft.com/purview/create-retention-policies)
- [Audit records for Copilot](https://learn.microsoft.com/purview/audit-copilot)
