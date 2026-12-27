import json
from datetime import date

from portfolio import ensure, result, unique


def execute(x):
    controls = unique(x["controls"])
    pack = {k: [] for k in controls}
    rejected = []
    today = date.fromisoformat(x["today"])
    for key, row in unique(x["evidence"]).items():
        c = controls[row["control"]]
        age = (today - date.fromisoformat(row["captured"])).days
        ensure(age >= 0, "Future evidence")
        if age <= c["ttl"] and row["reviewer"] != c["owner"]:
            pack[c["id"]].append(key)
        else:
            rejected.append(key)
    missing = {k: controls[k]["owner"] for k, v in pack.items() if not v}
    return result(
        {
            "coverage_pct": round(100 * (1 - len(missing) / len(pack)), 2),
            "collect": missing,
            "rejected": rejected,
        },
        missing,
        **{"index.json": json.dumps(pack, indent=2)},
    )
