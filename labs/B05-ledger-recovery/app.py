from portfolio import ensure, result, unique


def execute(x):
    ensure(x["point"] <= x["outage"] <= x["online"], "Timeline")
    a = unique(x["reference"])
    b = unique(x["restored"])
    mismatches = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
    elapsed = x["online"] - x["outage"]
    lost = x["outage"] - x["point"]
    delta = sum(t["cents"] for t in b.values()) - sum(t["cents"] for t in a.values())
    return result(
        {
            "recovery_minutes": elapsed,
            "loss_minutes": lost,
            "delta_cents": delta,
            "mismatches": mismatches,
        },
        [
            key
            for key, failed in [
                ("RTO", elapsed > x["rto"]),
                ("RPO", lost > x["rpo"]),
                ("Ledger", mismatches),
            ]
            if failed
        ],
    )
