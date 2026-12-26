# 4. Roll out by ring

Goal: widen the group only when the numbers say so.

1. Send `templates/user-notice.md` one week before the ring starts and record who finished the training.
2. Assign the licence to the ring group. Run the device rule in report-only for a week, read who would be blocked, then enforce it for the ring.
3. Fill in one row per ring in a copy of `data/ring-metrics.sample.csv` every week.
4. Ask the gate.

   ```bash
   python3 scripts/ring_gate.py config/copilot-hipaa-standard.json ring-metrics.csv
   ```
5. HOLD means the ring stays where it is. Fix the reason and ask again. Clinical staff come last.

Done when every ring is GO, and the privacy officer agreed each step in writing.
