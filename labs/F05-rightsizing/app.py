from portfolio import bounded, result, unique


def p95(values):
    return sorted(bounded(v, 0, 100) for v in values)[
        (95 * len(values) + 99) // 100 - 1
    ]


def execute(x):
    proposals = []
    holds = {}
    for name, r in unique(x["resources"]).items():
        if (
            r["critical"]
            or len(r["cpu"]) != len(r["memory"])
            or len(r["cpu"]) < bounded(x["days"], 7)
        ):
            holds[name] = "Critical resource or incomplete observations"
            continue
        cpu = p95(r["cpu"])
        memory = p95(r["memory"])
        saving = r["current_cents"] - r["smaller_cents"]
        if cpu >= 20 or memory >= 40 or saving <= 0:
            holds[name] = "Insufficient headroom or no savings"
            continue
        proposals.append(
            {
                "id": name,
                "owner": r["owner"],
                "cpu_p95": cpu,
                "memory_p95": memory,
                "estimated_monthly_cents": saving,
            }
        )
    return result(
        {
            "proposals": sorted(proposals, key=lambda p: -p["estimated_monthly_cents"]),
            "holds": holds,
        },
        holds,
    )
