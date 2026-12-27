import json
import re

from portfolio import result, unique


def execute(x):
    accepted = []
    reject = []
    total = 0
    for idx, row in enumerate(unique(x["rows"]).values(), 1):
        if (
            row["sensitive_auth"]
            or not re.fullmatch(r"tok_[A-Za-z0-9_-]{5,60}", row["token"])
            or not re.fullmatch("[A-Z]{3}", row["currency"])
            or re.search(r"\d{12}", row["token"])
        ):
            reject.append(idx)
            continue
        accepted.append({k: row[k] for k in ("token", "cents", "currency")})
        total += row["cents"]
    if len({r["currency"] for r in accepted}) > 1:
        raise ValueError("Mixed currencies")
    return result(
        {"accepted": len(accepted), "withheld": len(reject), "accepted_cents": total},
        reject,
        **({} if reject else {"minimized.json": json.dumps(accepted)}),
    )
