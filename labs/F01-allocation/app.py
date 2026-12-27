from collections import Counter

from ledger import allocate
from portfolio import bounded, ensure, result, unique


def execute(x):
    weights = {
        k: bounded(r["weight"], 1) for k, r in unique(x["weights"], "team").items()
    }
    ensure("shared" not in weights and "unassigned" not in weights, "Reserved team")
    direct = Counter()
    services = Counter()
    for row in unique(x["charges"]).values():
        ensure(row["currency"] == x["currency"], "Mixed currency")
        direct[
            row["team"]
            if row["team"] in weights or row["team"] == "shared"
            else "unassigned"
        ] += row["cents"]
        services[row["service"]] += row["cents"]
    diff = x["invoice"] - direct.total()
    allocated = allocate(direct.pop("shared", 0), weights)
    by_team = {
        k: {"direct": direct[k], "shared": v, "total": direct[k] + v}
        for k, v in allocated.items()
    }
    return result(
        {
            "teams": by_team,
            "unassigned": direct["unassigned"],
            "services": services,
            "invoice_difference": diff,
        },
        [
            k
            for k, v in [
                ("Reconcile invoice", diff),
                ("Resolve owner", direct["unassigned"]),
            ]
            if v
        ],
    )
