import mailbox
import re
import tempfile
from contextlib import closing
from email.message import EmailMessage
from pathlib import Path

from portfolio import ensure, result, unique


def execute(x):
    mapping = unique(x["accounts"], "source")
    unique(x["accounts"], "target")
    messages = unique(x["messages"])
    ensure(
        all(
            re.fullmatch(r"[\w.+-]+@[\w.-]+", r[key])
            for r in mapping.values()
            for key in ("source", "target")
        ),
        "Address",
    )
    pending = set(messages) - set(x["existing"])
    skipped = []
    moved = []
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "mail.mbox"
        with closing(mailbox.mbox(path)) as box:
            for key in sorted(pending):
                ensure(re.fullmatch("[A-Za-z0-9_-]+", key), "Message ID")
                row = messages[key]
                if row["sender"] not in mapping and row["recipient"] not in mapping:
                    skipped.append(key)
                    continue
                msg = EmailMessage()
                for field, header in [("sender", "From"), ("recipient", "To")]:
                    addr = row[field]
                    addr = mapping.get(addr, {}).get("target", addr)
                    ensure(re.fullmatch(r"[\w.+-]+@[\w.-]+", addr), "Address")
                    msg[header] = addr
                msg["Subject"] = row["subject"]
                msg["Message-ID"] = f"<{key}@migration.invalid>"
                msg.set_content(row["text"], cte="base64")
                box.add(msg)
                moved.append(key)
        with closing(mailbox.mbox(path, create=False)) as box:
            ensure(len(box) == len(moved), "Archive reconciliation failed")
        files = {"mail.mbox": path.read_bytes()} if not skipped else {}
    return result(
        {
            "migrated": moved if not skipped else [],
            "already_present": len(messages) - len(pending),
            "unmapped": skipped,
        },
        skipped,
        **files,
    )
