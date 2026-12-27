from datetime import date

from portfolio import result, unique


def execute(x):
    now = date.fromisoformat(x["today"])
    sources = unique(x["inventory"])
    queue = []
    for key, r in unique(x["requests"]).items():
        due = (date.fromisoformat(r["due"]) - now).days
        status = "verify identity"
        missing = []
        if r["verified"]:
            expected = {k for k, s in sources.items() if r["subject"] in s["subjects"]}
            missing = sorted(expected - set(r["complete"]))
            status = (
                "review scope"
                if not expected or expected != set(r["complete"])
                else "ready for reviewer"
            )
        queue.append(
            {
                "request": key,
                "owner": r["reviewer"],
                "days_left": due,
                "status": status,
                "missing": missing,
            }
        )
    queue.sort(key=lambda r: r["days_left"])
    return result(
        queue,
        [
            r["request"]
            for r in queue
            if r["days_left"] < 0 or r["status"] != "ready for reviewer"
        ],
    )
