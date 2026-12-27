from datetime import date, timedelta

from portfolio import bounded, ensure, result, unique


def execute(x):
    today = date.fromisoformat(x["today"])
    tasks = {}
    for tid, t in unique(x["tickets"]).items():
        if t["resolved"]:
            continue
        when = date.fromisoformat(t["opened"])
        ensure(when <= today, "Future ticket")
        due = when + timedelta(
            days={"critical": 2, "high": 7, "medium": 30, "low": 90}[t["severity"]]
        )
        group = tasks.setdefault(
            (t["owner"], t["asset"]),
            {"owner": t["owner"], "asset": t["asset"], "tickets": [], "due": str(due)},
        )
        group["tickets"].append(tid)
        group["due"] = min(group["due"], str(due))
    rows = sorted(tasks.values(), key=lambda a: a["due"])
    limit = bounded(x["slots"], 1)
    return result(
        {"scheduled": rows[:limit], "backlog": rows[limit:]},
        [a["asset"] for a in rows if date.fromisoformat(a["due"]) < today],
    )
