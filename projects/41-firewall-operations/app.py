from portfolio import bounded, ensure, result, unique


def execute(x):
    rules = unique(x["rules"])
    seen = {}
    groups = {}
    for e in x["events"]:
        ensure(e["minute"] <= x["now"], "Future event")
        if e["id"] in seen:
            ensure(e == seen[e["id"]], "Conflicting event")
            continue
        seen[e["id"]] = e
        r = rules[e["rule"]]
        group = groups.setdefault(
            (e["sensor"], r["id"]),
            {
                "sensor": e["sensor"],
                "rule": r["id"],
                "owner": r["owner"],
                "severity": bounded(r["severity"], 1, 5),
                "count": 0,
                "open": 0,
                "oldest": 0,
            },
        )
        group["count"] += 1
        if not e["ack"]:
            group["open"] += 1
            group["oldest"] = max(group["oldest"], x["now"] - e["minute"])
    queue = sorted(groups.values(), key=lambda g: (-g["severity"], -g["oldest"]))
    return result(
        queue,
        [
            g
            for g in queue
            if g["open"] and g["severity"] >= 4 and g["oldest"] > x["sla"]
        ],
    )
