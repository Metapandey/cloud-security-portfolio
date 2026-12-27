from collections import defaultdict
from datetime import date

from portfolio import ensure, result, unique


def execute(x):
    today = date.fromisoformat(x["today"])
    controls = unique(x["controls"])
    latest = {}
    matrix = defaultdict(dict)
    tickets = []
    for e in unique(x["evidence"]).values():
        date_taken = date.fromisoformat(e["captured"])
        k = e["control"]
        ensure(k in controls and date_taken <= today, "Invalid evidence")
        previous = latest.get(k)
        if not previous or (date_taken, not e["passed"]) > (
            previous[0],
            not previous[1]["passed"],
        ):
            latest[k] = (date_taken, e)
    for key, c in controls.items():
        ensure(c["references"], "Scope missing")
        expiry = date.fromisoformat(c["exception_end"])
        reason = "absent"
        if key in latest:
            captured, e = latest[key]
            reason = (
                "stale"
                if (today - captured).days > c["ttl"]
                else ("current" if e["passed"] else "failed")
            )
        if reason != "current":
            tickets.append(
                {
                    "control": key,
                    "owner": c["owner"],
                    "reason": reason,
                    "action": "recheck" if today <= expiry else "escalate",
                    "deadline": str(expiry),
                }
            )
        for r in c["references"]:
            matrix[r][key] = reason
    return result(matrix, tickets)
