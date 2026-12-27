from datetime import date, timedelta

from portfolio import bounded, ensure, result, unique


def execute(x):
    today = date.fromisoformat(x["as_of"])
    calendar = []
    for key, v in unique(x["vendors"]).items():
        for name, interval in [
            ("last_review", v["interval_days"]),
            ("rehearsal", x["rehearsal_days"]),
        ]:
            last = date.fromisoformat(v[name])
            ensure(last <= today, "Future evidence")
            due = last + timedelta(days=bounded(interval, 1, 3650))
            calendar.append(
                {
                    "supplier": key,
                    "task": name,
                    "owner": v["owner"],
                    "deadline": str(due),
                    "remaining": (due - today).days,
                }
            )
        if not v["exit_plan"]:
            calendar.append(
                {
                    "supplier": key,
                    "task": "exit_plan",
                    "owner": v["owner"],
                    "deadline": str(today),
                    "remaining": 0,
                }
            )
    calendar.sort(key=lambda t: t["deadline"])
    return result(calendar, [t for t in calendar if t["remaining"] <= 0])
