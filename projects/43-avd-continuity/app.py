from collections import Counter

from portfolio import bounded, result, unique


def execute(x):
    zones = Counter()
    isolated = []
    for name, p in unique(x["pools"]).items():
        if not (p["private"] and p["profiles"]):
            isolated.append(name)
        else:
            zones[p["zone"]] += p["capacity"]
    demand = bounded(x["demand"], 1)
    lost = {z: max(0, demand - (zones.total() - n)) for z, n in zones.items()}
    return result(
        {"usable": zones.total(), "excluded": isolated, "shortfall_by_failure": lost},
        isolated
        + [z for z, v in lost.items() if v]
        + ([] if zones else ["No usable pool"]),
    )
