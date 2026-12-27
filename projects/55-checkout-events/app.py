from collections import Counter, defaultdict, deque

from portfolio import bounded, ensure, result


def handler(records, window, limit):
    seen = {}
    queues = defaultdict(deque)
    sums = Counter()
    alerts = []
    for order in sorted(records, key=lambda row: row["minute"]):
        key = order["id"]
        if key in seen:
            ensure(seen[key] == order, "Conflicting retry")
            continue
        seen[key] = order
        user = order["account"]
        queue = queues[user]
        minute = order["minute"]
        while queue and minute - queue[0][0] > window:
            sums[user] -= queue.popleft()[1]
        queue.append((minute, order["cents"]))
        sums[user] += order["cents"]
        if sums[user] >= limit:
            alerts.append(
                {"order": key, "total_cents": sums[user], "volume": len(queue)}
            )
    return {
        "processed": len(seen),
        "retries": len(records) - len(seen),
        "total_cents": sum(o["cents"] for o in seen.values()),
    }, alerts


def execute(x):
    summary, alerts = handler(x["orders"], x["minutes"], bounded(x["limit_cents"], 1))
    return result(summary, alerts)
