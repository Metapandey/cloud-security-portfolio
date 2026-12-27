import json

from portfolio import bounded, ensure, result, unique


def execute(x):
    floors = unique(x["minimum"])
    approved = []
    holds = {}
    for key, r in unique(x["releases"]).items():
        scores = unique(r["evaluations"])
        issues = []
        if key == r["previous"] or r["reviewer"] == r["owner"]:
            issues.append("Rollback or independence")
        for name, floor in floors.items():
            s = scores.get(name)
            if not s:
                issues.append("Missing " + name)
                continue
            ensure(s["passed"] <= bounded(s["total"], 1), "Invalid results")
            if s["passed"] * 100 < s["total"] * bounded(floor["pct"], 0, 100):
                issues.append("Below floor " + name)
        issues.extend(
            k for k, v in unique(r["risks"]).items() if v["high"] and not v["resolved"]
        )
        if issues:
            holds[key] = issues
        else:
            approved.append(
                {"version": key, "reviewer": r["reviewer"], "rollback": r["previous"]}
            )
    return result(
        {"approved": approved, "held": holds},
        holds,
        **{"promotion.json": json.dumps(approved)},
    )
