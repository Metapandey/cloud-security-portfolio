from collections import Counter, defaultdict

from portfolio import bounded, ensure, result, unique


def execute(x):
    baselines = unique(x["baselines"], "model")
    stats = defaultdict(Counter)
    for b in unique(x["batches"]).values():
        ensure(max(b["blocked"], b["sensitive"]) <= b["requests"], "Invalid counts")
        stats[b["model"], b["release"]].update(
            {k: b[k] for k in ["requests", "blocked", "sensitive"]}
        )
    tickets = []
    metrics = []
    for (model, version), s in stats.items():
        base = baselines[model]
        n = bounded(s["requests"], 1, 10**16)
        prior = bounded(base["requests"], 1)
        ensure(base["blocked"] <= prior, "Invalid baseline")
        reason = "stable"
        if s["sensitive"]:
            reason = "Immediate privacy review"
        elif n < x["minimum"]:
            reason = "Collect more samples"
        elif s["blocked"] * prior > 2 * base["blocked"] * n:
            reason = "Review deployment regression"
        metrics.append(
            {
                "model": model,
                "release": version,
                "blocked_pct": round(s["blocked"] * 100 / n, 3),
                "status": reason,
            }
        )
        if reason != "stable":
            tickets.append(
                {
                    "model": model,
                    "release": version,
                    "prior": base["previous"],
                    "action": reason,
                }
            )
    return result(metrics, tickets)
