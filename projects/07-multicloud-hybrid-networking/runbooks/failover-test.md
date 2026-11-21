# Failover test

Run this in a change window with the application owners present. Replace placeholders with your own circuit, router and host names.

## Before you start

- [ ] Reachability matrix passes from every cloud to every cloud (`scripts/check-reachability.sh`)
- [ ] BGP sessions are up on all neighbours and received route counts match the plan
- [ ] Alerts from `queries/bgp-down-alert.kql` are routed to the on-call person
- [ ] A rollback person and a stop time are agreed
- [ ] Baseline throughput and latency recorded

## Test 1: lose the primary ExpressRoute link

1. Note the time. Start a continuous ping and a TCP check from an Azure test VM to an on-premises host and to an AWS test host.
2. Shut the primary neighbour (`neighbor 198.51.100.1 shutdown` on the router, or ask the provider to disable the primary port).
3. Watch the secondary session carry traffic. Record seconds of packet loss.
4. Run `queries/failover-timeline.kql` for the window.
5. Restore the primary. Confirm traffic returns to it and the secondary is idle again.

## Test 2: lose the AWS path

1. Shut the AWS neighbour on the router.
2. Confirm Azure and Google Cloud lose the AWS prefix and nothing else changes.
3. Restore, and confirm the prefix returns in each cloud's route table.

## Test 3: lose the Google Cloud path

Same as test 2 for the Google neighbour.

## Test 4: unexpected route

1. On a lab session, try to advertise a range that is not in the inbound prefix list.
2. Confirm the router rejects it and no other cloud learns it.

## Record

| Test | Start | Traffic restored | Loss in seconds | Pass or fail | Notes |
|---|---|---|---|---|---|
| 1 | | | | | |
| 2 | | | | | |
| 3 | | | | | |
| 4 | | | | | |

Targets to agree before you test: maximum loss for each test, and how many missed tests trigger a design review.

## After

- [ ] Sessions and routes back to the baseline
- [ ] Findings logged, with owners and dates
- [ ] Policy or timers changed in the repo, not on the router only
