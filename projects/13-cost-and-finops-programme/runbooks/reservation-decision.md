# Reservation and savings plan decision

Buy commitments last, after right-sizing and clean-up. A reservation on an oversized VM locks in the waste.

## Gate checks

| Check | Pass when |
|---|---|
| Right-sized | The VM has had 30 days of CPU and memory data and no open resize recommendation |
| Steady | The workload ran at least 95% of the hours in the last 90 days and is not being migrated or retired |
| Owner agrees | The service owner confirms the workload stays for the term |
| Scope | The reservation scope is chosen on purpose: shared across a billing scope for flexibility, or a single subscription for chargeback |
| Size flexibility | Instance size flexibility is on, so a later resize inside the family still uses the reservation |

## Choosing the term

| Situation | Choose |
|---|---|
| Normal steady production compute | 1 year |
| Known life of three years or more, for example a platform that will not move | 3 years, only for the part you are sure about |
| Shape of demand still changing (containers, scale sets, mixed families) | An Azure savings plan for compute instead of a VM reservation |
| Less than 95% uptime | Neither. Schedule it or leave it pay as you go |

## After the purchase

1. Record the reservation in the customer report with scope, term, quantity and the owner.
2. Review utilisation monthly. Under 90% for two months means the scope or quantity is wrong. Fix it, or exchange or return it inside the allowed terms.
3. Set a calendar item 60 days before the term ends to decide on renewal.

## Do not

- Buy for development and test machines that you plan to schedule off.
- Buy before the migration waves are finished (see project 05).
- Spread one customer's reservations across other customers without a written chargeback rule.
