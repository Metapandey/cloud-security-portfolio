import ipaddress
import json
import re

from portfolio import ensure, result, unique


def execute(x):
    ensure(
        re.fullmatch(r"[a-z](?:[a-z0-9-]{0,61}[a-z0-9])?", x["namespace"]), "Namespace"
    )
    networks = [ipaddress.IPv4Network(s) for s in x["approved"]]
    private = [
        ipaddress.IPv4Network(n)
        for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
    ]
    allow = []
    issues = []
    for key, e in unique(x["endpoints"]).items():
        addr = ipaddress.IPv4Address(e["ip"])
        if (
            e["port"] != 443
            or not any(addr in n for n in private)
            or sum(addr in n for n in networks) != 1
        ):
            issues.append(key)
            continue
        allow.append(
            {
                "to": [{"ipBlock": {"cidr": f"{addr}/32"}}],
                "ports": [{"port": 443, "protocol": "TCP"}],
            }
        )
    policy = {
        "apiVersion": "networking.k8s.io/v1",
        "kind": "NetworkPolicy",
        "metadata": {"name": "ai-private", "namespace": x["namespace"]},
        "spec": {
            "podSelector": {"matchLabels": {"app": "inference"}},
            "policyTypes": ["Egress"],
            "egress": allow,
        },
    }
    return result(
        {"approved": len(allow), "rejected": issues},
        issues,
        **({} if issues else {"network-policy.json": json.dumps(policy, indent=2)}),
    )
