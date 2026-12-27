from ledger import allocate
from portfolio import bounded, ensure, result, unique


def execute(x):
    rows = unique(x["namespaces"])
    ensure("idle" not in rows, "Reserved namespace")
    statement = {k: {} for k in [*rows, "idle"]}
    excess = {}
    for dim in ("cpu", "memory"):
        weights = {k: r[dim] for k, r in rows.items()}
        idle = bounded(x[dim + "_capacity"], 1) - sum(weights.values())
        if idle < 0:
            excess[dim] = -idle
            continue
        weights["idle"] = idle
        for k, v in allocate(x[dim + "_cents"], weights).items():
            statement[k][dim] = v
    if excess:
        return result({"capacity_shortfall": excess}, list(excess))
    for row in statement.values():
        row["total"] = sum(row.values())
    return result(statement)
