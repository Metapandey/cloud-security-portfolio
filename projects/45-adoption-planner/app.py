from collections import defaultdict

from portfolio import result, unique


def execute(x):
    roster = unique(x["people"])
    departments = defaultdict(lambda: {"headcount": 0, "assigned": 0, "active": 0})
    assigned = []
    blocked = []
    waiting = []
    review = []
    for pid, p in sorted(
        roster.items(), key=lambda pair: (not pair[1]["active"], pair[0])
    ):
        d = departments[p["department"]]
        d["headcount"] += 1
        if not (p["trained"] and p["approved"]):
            blocked.append(pid)
        elif len(assigned) >= x["seats"]:
            waiting.append(pid)
        else:
            assigned.append(pid)
            d["assigned"] += 1
            d["active"] += int(p["active"])
        if p["active"] and pid not in assigned:
            review.append(pid)
    for d in departments.values():
        d["activation_pct"] = (
            round(100 * d["active"] / d["assigned"], 1) if d["assigned"] else None
        )
    return result(
        {
            "allocated": assigned,
            "waitlist": waiting,
            "training_or_consent": blocked,
            "unused": x["seats"] - len(assigned),
            "departments": departments,
        },
        review,
    )
