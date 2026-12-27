import json
from itertools import product

from portfolio import ensure, result, unique


def execute(x):
    ensure(len(x["custodians"]) * len(x["types"]) <= 10000, "Scope too large")
    planned = set(product(x["custodians"], x["types"]))
    found = set()
    pending = []
    protected = []
    for key, s in unique(x["sources"]).items():
        pair = s["custodian"], s["type"]
        if pair not in planned:
            continue
        found.add(pair)
        if s["held"]:
            protected.append(key)
        else:
            pending.append(key)
    missing = sorted(planned - found)
    manifest = {
        "matter": x["matter"],
        "protected": protected,
        "unconfirmed": pending,
        "missing": missing,
    }
    return result(
        manifest,
        pending + missing,
        **{"preservation.json": json.dumps(manifest, indent=2)},
    )
