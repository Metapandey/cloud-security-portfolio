from collections import Counter

from portfolio import bounded, ensure, result, unique


def execute(x):
    days = bounded(x["days"], 1, x["period"])
    rates = unique(x["rates"], "model")
    budgets = unique(x["budgets"], "team")
    spent = Counter()
    tasks = Counter()
    models = Counter()
    for row in unique(x["usage"]).values():
        team = row["team"]
        ensure(team in budgets, "Missing budget")
        price = rates[row["model"]]
        cost = sum(
            row[key] * price[key + "_per_million"] for key in ["input", "output"]
        )
        spent[team] += cost
        models[row["model"]] += cost
        tasks[team] += int(row["completed"])
    report = {}
    alerts = []
    for team, b in budgets.items():
        raw = spent[team]
        cap = b["cents"]
        estimate = (raw * x["period"] + days * 1000000 - 1) // (days * 1000000)
        report[team] = {
            "spent_microcents": raw,
            "forecast_cents": estimate,
            "remaining_cents": cap - estimate,
            "successful": tasks[team],
            "microcents_per_success": round(raw / tasks[team]) if tasks[team] else None,
        }
        if estimate > cap:
            alerts.append(team)
    return result({"teams": report, "model_microcents": models}, alerts)
