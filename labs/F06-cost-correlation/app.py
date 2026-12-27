from collections import defaultdict
from statistics import median

from portfolio import ensure, result, unique


def execute(x):
    index = defaultdict(list)
    out = []
    cases = []
    for e in unique(x["signals"]).values():
        index[e["scope"]].append(e)
    for key, c in unique(x["charges"]).items():
        ensure(len(c["history"]) >= 3, "Insufficient baseline")
        base = median(c["history"])
        if c["cents"] <= base or c["cents"] < base * 2:
            continue
        ids = sorted(
            e["id"]
            for e in index[c["scope"]]
            if abs(e["minute"] - c["minute"]) <= x["minutes"]
        )
        out.append(
            {
                "bill": key,
                "median_cents": base,
                "signal_ids": ids,
                "owner": "SOC" if ids else "FinOps",
            }
        )
        if ids:
            cases.append(key)
    return result(out, cases)
