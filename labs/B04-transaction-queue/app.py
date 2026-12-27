from collections import Counter, defaultdict, deque

from portfolio import bounded, result, unique


def execute(x):
    queue = defaultdict(deque)
    totals = Counter()
    cases = {}
    for t in sorted(unique(x["transactions"]).values(), key=lambda r: r["minute"]):
        alias = t["account"]
        win = queue[alias]
        while win and t["minute"] - win[0]["minute"] > x["minutes"]:
            totals[alias] -= win.popleft()["cents"]
        win.append(t)
        totals[alias] += t["cents"]
        if (
            len(win) >= bounded(x["minimum"], 1)
            and totals[alias] >= x["limit_cents"]
            and totals[alias] > cases.get(alias, {}).get("peak", -1)
        ):
            cases[alias] = {
                "peak": totals[alias],
                "orders": [item["id"] for item in win],
                "end": t["minute"],
            }
    return result({"processed": len(x["transactions"]), "cases": cases}, cases)
