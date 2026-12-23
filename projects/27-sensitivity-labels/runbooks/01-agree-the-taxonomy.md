# 1. Agree the taxonomy

Goal: one short scale of labels, each with a plain meaning, an owner and a handling rule, signed off before anything is built.

1. Run a working session with security, compliance, legal, messaging, collaboration and two or three business teams. Bring `config/label-standard.json` and the table in this folder's README.
2. Settle the scale. Keep the top level to five labels or fewer (TAX-01) and at most four sublabels under any parent (TAX-02). Four tiers is the usual answer: Public, General, Confidential and Highly Confidential.
3. For each label write three things a user can read in ten seconds: the tooltip (200 characters or fewer), the admin description and the handling rule. Examples are in the standard. Use the words your staff use.
4. Decide which labels protect with encryption and which only mark. A good start is marking from Confidential up and encryption from Highly Confidential up (PRO-01, PRO-04).
5. Decide the sharing limits per tier: who may get an Anyone link, which tier may go to named outside people, which tier may be downloaded to an unmanaged device. Put them in `sharingRules` in the standard.
6. Name the owner of the taxonomy, the approver for exceptions and the pilot group. Record the date of the next review.
7. Run `python3 scripts/validate_labels.py config/label-standard.json`. It fails when the taxonomy, policies and rules disagree.

Done when the standard is signed off, every label has an owner and a handling rule, and the pilot group is named.
