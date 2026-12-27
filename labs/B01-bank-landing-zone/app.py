import ipaddress
import json
from itertools import combinations

from portfolio import result, unique


def execute(x):
    zones = unique(x["zones"])
    errors = []
    plan = {}
    if set(zones) != {"development", "production", "audit"}:
        errors.append("Missing or unexpected zone")
    for a, b in combinations(zones.values(), 2):
        if a["subscription"] == b["subscription"] or a["owner"] == b["owner"]:
            errors.append([a["id"], b["id"], "separation"])
        if ipaddress.ip_network(a["network"]).overlaps(
            ipaddress.ip_network(b["network"])
        ):
            errors.append([a["id"], b["id"], "overlap"])
    private = [
        ipaddress.IPv4Network(n)
        for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
    ]
    for key, row in zones.items():
        net = ipaddress.IPv4Network(row["network"])
        if (
            not row["private"]
            or not row["logs"]
            or not any(net.subnet_of(n) for n in private)
            or net.prefixlen > 24
        ):
            errors.append([key, "boundary"])
            continue
        plan[key] = {
            "subscription": row["subscription"],
            "subnets": dict(
                zip(
                    ["services", "endpoints", "management", "reserve"],
                    map(str, net.subnets(prefixlen_diff=2)),
                )
            ),
            "log_sink": zones.get("audit", {}).get("subscription"),
        }
    return result(
        {"zones": len(plan)},
        errors,
        **({} if errors else {"network-plan.json": json.dumps(plan, indent=2)}),
    )
