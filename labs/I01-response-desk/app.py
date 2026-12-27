from statistics import mean

from portfolio import result, unique


def execute(x):
    evidence = unique(x["custody"])
    tickets = {}
    elapsed = []
    restore = []
    for name, c in unique(x["cases"]).items():
        times = [
            c[k]
            for k in (
                "start",
                "preserved",
                "approved",
                "contained",
                "restored",
                "review",
            )
        ]
        gaps = []
        if times != sorted(times) or c["approved"] >= c["contained"]:
            gaps.append("Reconcile chronology")
        if c["owner"] == c["lead"]:
            gaps.append("Independent authority")
        if not c["artifacts"]:
            gaps.append("No evidence")
        for ref in c["artifacts"]:
            e = evidence.get(ref)
            if (
                not e
                or e["case"] != name
                or e["collector"] == e["recipient"]
                or not c["start"] <= e["time"] <= c["preserved"]
            ):
                gaps.append("Custody " + ref)
        if gaps:
            tickets[name] = gaps
        else:
            elapsed.append(c["contained"] - c["start"])
            restore.append(c["restored"] - c["start"])
    return result(
        {
            "accepted": len(elapsed),
            "mean_containment": mean(elapsed) if elapsed else None,
            "mean_recovery": mean(restore) if restore else None,
            "remediation": tickets,
        },
        tickets,
    )
