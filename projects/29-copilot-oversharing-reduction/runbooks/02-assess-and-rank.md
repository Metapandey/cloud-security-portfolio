# 2. Assess and rank

Goal: a ranked list of sites with a first action for each, and a clear yes or no on wider licensing.

1. Run the assessment on the filled inventory.

   ```bash
   python3 scripts/assess_exposure.py config/oversharing-standard.json site-inventory.csv --probes data/probe-cases.sample.json
   ```
2. Read the top of the list with the site owners. A score is a reason to look, not a verdict. A site that is open on purpose should carry the Public label, and then it is not scored.
3. Check three sites by hand against the real admin center, one from each of Critical, Medium and Low. If the tier feels wrong, change a weight in the standard and write the reason in the commit message. Do not change the tier by hand.
4. Read the gate. HOLD with reasons is the normal first result.
5. Write the plan.

   ```bash
   python3 scripts/cleanup_plan.py config/oversharing-standard.json site-inventory.csv --markdown plan.md --csv plan.csv
   ```

Done when each owner has seen their sites, the plan is agreed, and the gate reasons are written down.
