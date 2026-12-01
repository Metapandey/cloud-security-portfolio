# 05. Tune Cloud Armor before blocking

Goal: switch the WAF rules from preview to enforce without blocking real customers.

The Terraform ships every rule in preview (`armor_preview = true`). In preview a rule logs what it would deny and lets the request through.

## Steps

1. **Run in preview for two weeks** under normal traffic, including any batch jobs and partner integrations.

2. **Find the matches.**

   ```bash
   gcloud logging read "$(grep -v '^--' queries/cloud-armor-blocked.logging)" --project PROJECT_ID --freshness 14d --format json
   ```

   Or run `queries/cloud-armor-by-rule.sql` in BigQuery if the load balancer logs go to a dataset.

3. **Sort each rule and path into one of three groups.**
   - Real attack traffic: no action, this is what the rule is for.
   - A known good client or a path that the rule trips on: write an exclusion for that path or rule signature, or lower the sensitivity of that rule. Do not turn the rule off for the whole site.
   - Unknown: keep the rule in preview for one more week.

4. **Enforce one rule at a time**, starting with the SQL injection and remote code execution sets. Set `armor_preview = false` for all, or split the variable per rule if you need a staged switch.

5. **Check the rate limit.** Look at the highest request rate per client IP in a normal week and set `rate_limit_per_minute` above it with headroom. Corporate NAT addresses can look like one noisy client.

6. **Keep Adaptive Protection on** and review its alerts. It learns the normal traffic shape and suggests rules during an attack.

## Rollback

Set `armor_preview = true` and apply. Requests flow again within a minute. Keep the change ticket open until a full week shows no complaints.

## Done when

All WAF rules are enforced, a test request with a known attack string returns 403, and the support desk has seen no new blocks for a week.
