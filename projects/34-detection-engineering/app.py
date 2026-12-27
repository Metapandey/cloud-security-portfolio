from portfolio import ensure, result


def execute(x):
    last = {}
    alerts = {}
    for e in sorted(x["events"], key=lambda a: a["minute"]):
        t = e["minute"]
        u = e["user"]
        ensure(e["type"] in ["risk", "grant", "dismissed"], "Unknown observation")
        if e["type"] == "risk":
            last[u] = t
        elif e["type"] == "dismissed":
            last.pop(u, None)
        elif u in last and t - last[u] <= x["minutes"]:
            alerts[u] = [last[u], t]
    real = set(x["labels"])
    found = set(alerts)
    hits = len(real & found)
    return result(
        {
            "alerts": alerts,
            "precision": hits / len(found) if found else None,
            "recall": hits / len(real),
            "missed": sorted(real - found),
            "false_alerts": sorted(found - real),
        },
        sorted(real ^ found),
    )
