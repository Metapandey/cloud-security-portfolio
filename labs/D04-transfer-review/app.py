from collections import Counter

from portfolio import bounded, result, unique


def execute(x):
    count = Counter()
    relevant = 0
    for e in unique(x["transfers"]).values():
        if e["sensitive"] and not e["managed"]:
            count[e["alias"], e["day"]] += e["files"]
            relevant += 1
    cases = [
        {"alias": k[0], "day": k[1], "volume": v, "step": "Independent privacy review"}
        for k, v in count.most_common()
        if v >= bounded(x["threshold"], 1)
    ]
    return result({"eligible_batches": relevant, "total_files": count.total()}, cases)
