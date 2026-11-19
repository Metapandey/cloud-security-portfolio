# Using the landing zone as an onboarding standard

The same landing zone is deployed for each new customer or business unit. What changes per customer is the parameter file. What does not change is the structure, the policy baseline and the logging.

## What stays fixed

- Management group layout (`mgmt-groups.bicep`)
- Policy baseline initiative and its assignment (`policy.bicep`)
- Hub and spoke layout, central workspace, Key Vault pattern (`main.bicep` and `modules/platform.bicep`)
- Defender plan list and activity log export

## What the customer decides

| Input | Where | Notes |
|---|---|---|
| Prefix | `prefix` | Used in names. Keep it short and lower case. |
| Region and allowed regions | `location`, `allowedLocations` | Driven by data residency needs. |
| Address spaces | `hubAddressSpace`, `spokeAddressSpace` in the module | Must not overlap with on-premises or other spokes. |
| Firewall in the hub | `deployFirewall` | Off for small labs. On when egress control is required. |
| Retention | `logRetentionDays` | Longer for regulated customers. |
| Regulatory initiatives | `regulatoryInitiativeIds` | One per framework the customer is held to. |
| Enforcement | `enforcementMode` | Start at `DoNotEnforce`, review non-compliance, then switch to `Default`. |

## Rollout order

1. Deploy management groups and move the platform subscription in.
2. Deploy policy in report-only mode and wait one full compliance scan (about 24 hours).
3. Review non-compliant resources with `queries/policy-compliance.arg.kql`. Fix, or record an exemption with an owner and an expiry date.
4. Switch `enforcementMode` to `Default`.
5. Deploy the platform subscription template.
6. Run `scripts/verify.sh` and attach the output to the onboarding record.
7. Onboard servers outside Azure with `scripts/arc-onboard.sh` where needed.

## Exceptions

Every exemption records who asked for it, why, which policy, and when it expires. Review them monthly. An exemption with no expiry date is a gap.
