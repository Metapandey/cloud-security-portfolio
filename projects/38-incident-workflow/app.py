from portfolio import result, unique


def execute(x):
    order = ["opened", "preserved", "approved", "contained", "restored", "reviewed"]
    timeline = {}
    issues = []
    prior = -1
    for e in unique(x["events"], "reference").values():
        i = len(timeline)
        action = e["action"]
        if i >= len(order) or action != order[i] or e["minute"] < prior:
            issues.append("Invalid transition at " + e["reference"])
            break
        if action == "approved" and e["actor"] == timeline["preserved"]["actor"]:
            issues.append("Independent approval required")
            break
        timeline[action] = e
        prior = e["minute"]
    if len(timeline) < len(order):
        issues.append("Next step " + order[len(timeline)])
    metrics = {
        key: timeline[key]["minute"] - timeline["opened"]["minute"]
        for key in ["contained", "restored"]
        if key in timeline
    }
    return result(
        {"case": x["case"], "accepted": timeline, "elapsed_minutes": metrics}, issues
    )
