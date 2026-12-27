from collections import Counter

from portfolio import bounded, ensure, result, unique


def execute(x):
    window = bounded(x["window"], 1)
    threshold = bounded(x["threshold_pct"], 1, 100)
    totals = Counter()
    blocks = Counter()
    for e in unique(x["events"]).values():
        key = e["model"], e["minute"] // window * window
        ensure(e["blocked"] <= e["total"] and e["total"] > 0, "Bad counts")
        totals[key] += e["total"]
        blocks[key] += e["blocked"]
    rows = []
    tickets = []
    for key, n in sorted(totals.items()):
        row = {
            "model": key[0],
            "start": key[1],
            "requests": n,
            "rate_pct": round(100 * blocks[key] / n, 2),
        }
        rows.append(row)
        if n >= x["minimum"] and 100 * blocks[key] >= threshold * n:
            tickets.append(
                dict(**row, action="Pause expansion and review deployment change")
            )
    return result(rows, tickets)
