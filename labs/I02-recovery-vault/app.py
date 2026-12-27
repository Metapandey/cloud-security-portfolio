import re
import zipfile
from io import BytesIO

from portfolio import ensure, result, unique


def execute(x):
    candidates = [
        p
        for p in unique(x["points"]).values()
        if p["minute"] <= x["cutoff"] and p["locked"] and p["verified"]
    ]
    if not candidates or not x["authorized"]:
        return result({}, ["No authorized recovery point"])
    point = max(candidates, key=lambda p: p["minute"])
    age = x["cutoff"] - point["minute"]
    if age > x["max_loss"]:
        return result({"loss_minutes": age}, ["RPO exceeded"])
    files = unique(point["files"], "path")
    ensure(files, "Empty snapshot")
    stream = BytesIO()
    names = set()
    with zipfile.ZipFile(stream, "w") as archive:
        for name, r in files.items():
            ensure(
                re.fullmatch(r"[A-Za-z0-9_-]{1,64}\.(txt|json|csv)", name)
                and name.lower() not in names,
                "Filename",
            )
            names.add(name.lower())
            archive.writestr(zipfile.ZipInfo("restored-" + name), r["content"].encode())
    with zipfile.ZipFile(stream) as check:
        ensure(
            check.testzip() is None
            and all(
                check.read("restored-" + n) == r["content"].encode()
                for n, r in files.items()
            ),
            "Verification failed",
        )
    return result(
        {"selected": point["id"], "count": len(files), "loss_minutes": age},
        **{"recovery.zip": stream.getvalue()},
    )
