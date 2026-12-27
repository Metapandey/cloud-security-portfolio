from portfolio import result, unique


def execute(x):
    items = {}
    before = after = 0
    for k, r in unique(x["components"]).items():
        rate = r["unit_cents"] * r["hours"]
        items[k] = (r["after"] - r["before"]) * rate
        before += r["before"] * rate
        after += r["after"] * rate
    delta = after - before
    authorized = (
        x["author"] != x["approver"]
        and x["approved_change"] == x["change"]
        and x["approved_limit"] >= delta
    )
    return result(
        {
            "before": before,
            "after": after,
            "delta": delta,
            "by_component": items,
            "within_tolerance": delta <= x["tolerance"],
            "approved": authorized,
        },
        ["Budget approval needed"] if delta > x["tolerance"] and not authorized else [],
    )
