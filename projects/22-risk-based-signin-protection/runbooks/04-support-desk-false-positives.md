# 4. Support desk and false positives

Goal: a user who trips a detection for a harmless reason is back at work the same day, and an attacker who trips one is not waved through.

1. Run the triage on the risky users report and the context file (travel, approved egress, device enrolments):

   ```bash
   python3 scripts/triage.py config/risk-standard.json exports/risky-users.json exports/context.json
   ```

2. Work the table from the top:
   - `CONFIRM_COMPROMISED` and `INVESTIGATE` go to an analyst. The analyst approves any confirm, session revoke or disable.
   - `SUPPORT_CALLBACK` goes to the desk. Use `templates/support-desk-callback-script.md`, then dismiss or escalate.
   - `WAIT` needs nothing. `REMEDIATED` is noted in the weekly review.
3. Fill in `templates/risky-user-case-record.md` for every dismiss and every confirm.
4. Keep the context fresh. When a person travels, ask for the record first. When a new office or VPN egress appears, add it to the approved list.
5. A detection type that the desk dismisses most of the time is a tuning input, not a desk problem. Take it to the weekly review.

Done when every case has a record and no high risk user was dismissed on context alone.
