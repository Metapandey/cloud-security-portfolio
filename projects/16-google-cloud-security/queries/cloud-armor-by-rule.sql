-- BigQuery SQL over a log sink dataset that holds load balancer logs.
-- Counts matches per Cloud Armor rule and request path in the last 7 days.
-- Replace the dataset and table with your own sink destination.
SELECT
  COALESCE(jsonPayload.previewSecurityPolicy.name, jsonPayload.enforcedSecurityPolicy.name) AS policy,
  COALESCE(jsonPayload.previewSecurityPolicy.priority, jsonPayload.enforcedSecurityPolicy.priority) AS rule_priority,
  httpRequest.requestUrl AS url,
  COUNT(*) AS matches
FROM `contoso-security-lab.lb_logs.requests`
WHERE timestamp > TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 7 DAY)
  AND (jsonPayload.previewSecurityPolicy.outcome = 'DENY'
       OR jsonPayload.enforcedSecurityPolicy.outcome = 'DENY')
GROUP BY policy, rule_priority, url
ORDER BY matches DESC
LIMIT 50;
