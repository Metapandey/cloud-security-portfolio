from portfolio import bounded, result, unique


def execute(x):
    apps = unique(x["apps"])
    decisions = {}
    for key, r in unique(x["requests"]).items():
        app = apps.get(r["app"])
        reasons = []
        if not app or not set(app["groups"]).intersection(r["groups"]):
            reasons.append("scope")
        if not r["mfa"]:
            reasons.append("mfa")
        if not r["compliant"]:
            reasons.append("device")
        if r["expires"] <= x["now"]:
            reasons.append("expired")
        expiry = (
            None
            if reasons
            else min(r["expires"], x["now"] + bounded(app["ttl"], 1, 1440))
        )
        decisions[key] = {"allow": not reasons, "reasons": reasons, "expires": expiry}
    return result(decisions, [k for k, d in decisions.items() if not d["allow"]])
