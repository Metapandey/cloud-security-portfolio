# 5. Tuning and weekly review

Goal: keep the four detections useful. A rule that fires on every Monday morning gets ignored.

1. Once a week, list last week's incidents for the four rules with their closing reason. Use `templates/tuning-log.md`.
2. For each rule, count true positives, benign positives and false positives. A rule with more than half benign or false needs a change, not more analysts.
3. Change one thing at a time and record it with `templates/detection-change-record.md`:
   - ID-01: raise `minUsers`, or add shared egress addresses that cause noise to a watchlist and exclude them
   - ID-02: add genuinely approved apps to the `ApprovedApps` watchlist with an owner
   - ID-03: do not widen the privileged role list to reduce noise. Fix the process that makes permanent assignments
   - ID-04: raise `minBaseline` for users who travel, or lengthen `correlation`
4. After any change, edit the standard first, then the KQL `let` line, then run:

   ```bash
   python3 scripts/check_detections.py config/detection-standard.json
   ```

   It fails if the query and the standard disagree or if the sample alerts change.
5. Add a sample case for every new false positive pattern to `data/` and to `data/expected-alerts.json`, so the next change cannot bring it back.
6. Review the watchlists. Remove accounts that left, add new break-glass and privileged accounts.

Done when every rule has a closing reason on every incident, every change is recorded and the checker passes.
