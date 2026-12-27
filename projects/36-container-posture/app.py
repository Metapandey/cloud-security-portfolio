import json

from portfolio import result, unique


def execute(x):
    desired = {
        "runAsNonRoot": True,
        "readOnlyRootFilesystem": True,
        "allowPrivilegeEscalation": False,
        "privileged": False,
    }
    patches = {}
    for name, workload in unique(x["workloads"]).items():
        containers = []
        if not workload["containers"]:
            raise ValueError("Empty pod")
        for key, c in unique(workload["containers"], "name").items():
            drift = {k: v for k, v in desired.items() if c[k] != v}
            if drift:
                containers.append({"name": key, "securityContext": drift})
        if containers:
            patches[name] = {"spec": {"template": {"spec": {"containers": containers}}}}
    return result(
        {"total": len(x["workloads"]), "changes": patches},
        patches,
        **{"patches.json": json.dumps(patches, indent=2)},
    )
