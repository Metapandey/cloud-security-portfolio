import ipaddress

from portfolio import ensure, result, unique


def parts(s):
    ensure(
        s.startswith("/") and all(k not in ("", ".", "..") for k in s[1:].split("/")),
        "Scope",
    )
    return s.split("/")


def execute(x):
    traces = {}
    networks = [ipaddress.ip_network(r) for r in x["routes"]]
    for key, r in unique(x["requests"]).items():
        scope = parts(r["scope"])
        routed = any(ipaddress.ip_address(r["destination"]) in n for n in networks)
        allowed = any(
            g["principal"] == r["principal"]
            and r["action"] in g["actions"]
            and scope[: len(parts(g["scope"]))] == parts(g["scope"])
            for g in x["grants"]
        )
        traces[key] = [
            label
            for ok, label in [
                (routed, "Review routing table"),
                (allowed, "Check scoped role assignment"),
            ]
            if not ok
        ]
    return result(traces, [k for k, v in traces.items() if v])
