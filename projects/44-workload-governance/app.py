from portfolio import result, unique


def execute(x):
    models = unique(x["models"])
    queue = []
    for alias, w in unique(x["workloads"]).items():
        m = models.get(w["model"])
        gaps = []
        if not m:
            gaps.append("Unknown deployment")
        else:
            if w["classification"] not in m["classes"]:
                gaps.append("Data class")
            if w["region"] not in m["regions"]:
                gaps.append("Region")
            if m["logging"] and w["classification"] != "public":
                gaps.append("Content logging")
        if not w["managed_identity"]:
            gaps.append("Identity")
        if gaps:
            queue.append({"workload": alias, "owner": w["owner"], "review": gaps})
    return result(
        {"approved": len(x["workloads"]) - len(queue), "exceptions": queue},
        [q["workload"] for q in queue],
    )
