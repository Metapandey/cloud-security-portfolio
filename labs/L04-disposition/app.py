from datetime import date

from portfolio import result, unique


def execute(x):
    today = date.fromisoformat(x["today"])
    keep = {}
    eligible = []
    wait = []
    for key, r in unique(x["records"]).items():
        if r["matter"] in x["held_matters"]:
            keep[key] = "Legal hold"
        elif date.fromisoformat(r["expires"]) > today:
            keep[key] = "Unexpired"
        elif len({a.strip().casefold() for a in r["approvers"]}) < 2:
            wait.append(key)
        else:
            eligible.append(key)
    return result(
        {"preserve": keep, "approval_needed": wait, "eligible_for_review": eligible},
        wait + [k for k, v in keep.items() if v == "Legal hold"],
    )
