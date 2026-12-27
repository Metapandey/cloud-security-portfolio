from portfolio import bounded, ensure, result, unique


def version(v):
    parts = v.split(".")
    ensure(1 <= len(parts) <= 4 and all(p.isdecimal() for p in parts), "Version")
    return tuple(map(int, parts)) + (0,) * (4 - len(parts))


def execute(x):
    batch = bounded(x["batch"], 1, 1000)
    pending = []
    blocked = {}
    current = []
    for name, d in sorted(unique(x["devices"]).items()):
        gaps = [k for k in ("managed", "encrypted") if not d[k]]
        if d["seen_days"] > 30:
            gaps.append("stale")
        if gaps:
            blocked[name] = gaps
        elif version(d["version"]) < version(x["version"]):
            pending.append(name)
        else:
            current.append(name)
    rings = [pending[:1]] if pending else []
    rings.extend(pending[i : i + batch] for i in range(1, len(pending), batch))
    return result({"current": current, "rings": rings, "remediation": blocked}, blocked)
