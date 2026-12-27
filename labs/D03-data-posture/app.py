from collections import Counter

from portfolio import bounded, result, unique


def execute(x):
    queue = []
    owners = Counter()
    for k, r in unique(x["stores"]).items():
        factors = {
            "sensitivity": {
                "public": 0,
                "internal": 2,
                "confidential": 4,
                "unknown": 5,
            }[r["classification"]],
            "reach": min(5, r["audience"] // 10),
            "public_access": 6 * int(r["public"]),
            "plaintext": 5 * int(not r["encrypted"]),
        }
        score = sum(factors.values())
        queue.append({"id": k, "score": score, "owner": r["owner"], "factors": factors})
        if score >= bounded(x["threshold"], 1, 21):
            owners[r["owner"]] += 1
    return result(
        {"ranking": sorted(queue, key=lambda r: -r["score"]), "backlog": owners}, owners
    )
