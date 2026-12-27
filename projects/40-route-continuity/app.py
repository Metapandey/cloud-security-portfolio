import ipaddress

from portfolio import result, unique


def execute(x):
    routes = [
        (ipaddress.ip_network(p["prefix"]), p)
        for p in unique(x["paths"]).values()
        if p["healthy"]
    ]
    matrix = {}
    issues = []
    for address in x["destinations"]:
        ip = ipaddress.ip_address(address)
        choices = sorted(
            [(net, p) for net, p in routes if ip in net],
            key=lambda pair: (
                -pair[0].prefixlen,
                -pair[1]["preference"],
                pair[1]["id"],
            ),
        )
        primary = choices[0][1] if choices else None
        backup = next(
            (p["id"] for _, p in choices if p["vendor"] != primary["vendor"]), None
        )
        matrix[address] = {
            "primary": primary["id"] if primary else None,
            "alternate": backup,
        }
        if not backup:
            issues.append(address)
    return result(matrix, issues)
