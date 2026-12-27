import json
from email.message import EmailMessage

from portfolio import bounded, ensure, result, unique


def execute(x):
    old = unique(x["baseline"])
    new = unique(x["current"])
    changes = []
    for r in [*old.values(), *new.values()]:
        bounded(r["port"], 1, 65535)
        ensure(r["action"] in ("allow", "deny"), "Action")
    for name in sorted(old.keys() | new.keys()):
        before = old.get(name)
        after = new.get(name)
        if before != after and any(
            r and r["port"] in x["protected"] for r in (before, after)
        ):
            changes.append({"rule": name, "expected": before, "current": after})
    files = {}
    if changes:
        msg = EmailMessage()
        msg["Subject"] = "Protected rule changes require review"
        msg.set_content(
            f"{len(changes)} changes. Compare the attached baseline with the approved change record. No automatic updates."
        )
        msg.add_attachment(
            json.dumps(changes, indent=2).encode(),
            maintype="application",
            subtype="json",
            filename="rollback.json",
        )
        files = {
            "review.eml": msg.as_bytes(),
            "rollback.json": json.dumps(changes, indent=2),
        }
    return result({"changes": len(changes)}, [e["rule"] for e in changes], **files)
