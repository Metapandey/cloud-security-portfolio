# Support desk callback script

Use this when `triage.py` gives SUPPORT_CALLBACK, or when a user rings in saying "I was asked for a password change and I did not do anything odd".

1. Do not use the number or chat thread the request came from. Call the mobile number held in the HR system, or message the manager on the company chat.
2. Ask the user to say, in their own words, what they were doing at the time of the sign-in (place, device, app).
3. Check two things only the user would know. Examples: the last app they opened, the name of their manager, the device they use daily. Do not ask for a password or an MFA code, ever.
4. Compare the answer with the detection. Travel, a new laptop or the approved VPN explain the detection. Anything else does not.
5. If it matches and the user can show the sign-in was theirs, dismiss the risk in Identity Protection and fill in the case record.
6. If anything is off, the user cannot be reached or the account is an admin, do not dismiss. Hand the case to the analyst and tell the user the account is under review.
7. If the user is locked out because of a policy block, do not remove the policy. Hand over to the analyst, who decides on a password reset and a Temporary Access Pass.
