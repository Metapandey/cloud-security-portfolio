import json

from portfolio import bounded, result, unique


def execute(x):
    grants = unique(x["clients"])
    balance = {k: g["quota"] for k, g in grants.items()}
    manifest = []
    deny = {}
    for key, r in unique(x["requests"]).items():
        caller = r["principal"]
        g = grants.get(caller)
        cost = bounded(r["tokens"], 1)
        if (
            not r["verified"]
            or not r["private"]
            or not g
            or r["audience"] != g["audience"]
            or r["model"] not in g["models"]
        ):
            deny[key] = "scope"
        elif balance[caller] < cost:
            deny[key] = "quota"
        else:
            balance[caller] -= cost
            manifest.append(
                {"request": key, "deployment": r["model"], "reserved": cost}
            )
    return result(
        {"routes": manifest, "remaining": balance, "denied": deny},
        deny,
        **{"approved.json": json.dumps(manifest)},
    )
