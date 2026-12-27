from collections import Counter

from portfolio import result, unique


def execute(x):
    totals = Counter()
    kept = {}
    queue = []
    for name, r in unique(x["resources"]).items():
        reason = next(
            (
                reason
                for match, reason in [
                    (r["kind"] not in ("disk", "public_ip"), "unsupported"),
                    (r["protected"], "protected"),
                    (r["attached"], "in use"),
                    (r["idle_days"] < x["minimum_days"], "grace period"),
                ]
                if match
            ),
            None,
        )
        if reason:
            kept[name] = reason
            continue
        totals[r["owner"]] += r["monthly_cents"]
        queue.append(
            {"asset": name, "owner": r["owner"], "estimated_cents": r["monthly_cents"]}
        )
    return result(
        {
            "kept": kept,
            "monthly_cents_by_owner": dict(totals),
            "annualized_cents": 12 * totals.total(),
        },
        queue,
    )
