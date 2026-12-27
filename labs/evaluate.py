"""Local decision support on synthetic records. No service calls or enforcement."""
import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LABS = {x["id"]: x for x in json.loads((ROOT / "catalog.json").read_text(encoding="utf8"))}


def validate(value, template):
    if type(value) is not type(template):
        raise ValueError("Unexpected field type")
    if isinstance(value, dict):
        if value.keys() != template.keys():
            raise ValueError("Unexpected or missing fields")
        for key, item in value.items():
            validate(item, template[key])
    if isinstance(value, list):
        if not value:
            raise ValueError("Missing observations")
        for i, item in enumerate(value):
            validate(item, template[i % len(template)])
    if isinstance(value, int) and not isinstance(value, bool):
        if abs(value) > 10**10:
            raise ValueError("Value outside lab range")


def assess(code, x):
    """Return a pass flag and a redacted measurement for the specific lab."""
    if code == "F01":
        teams = Counter()
        for team, charge in x["charges"]:
            teams[team.strip() or "unassigned"] += charge
        return teams.total() == x["invoice"] and not teams["unassigned"], dict(teams)
    if code == "F02":
        total = x["input_k"] * x["input_rate"] + x["output_k"] * x["output_rate"]
        forecast = total * 30 / x["days"]
        return forecast <= x["cap"] and not x["logged_body"], {"spent": total, "30_days": round(forecast, 2)}
    if code == "F03":
        delta = x["proposed"] - x["current"]
        signed = bool(x["approver"].strip()) and x["approver"] != x["author"]
        return delta <= x["tolerance"] or signed, {"delta": delta}
    if code == "F04":
        idle = x["capacity"] - sum(x["hours"].values())
        if idle < 0:
            return False, {"excess_hours": -idle}
        allocation = {k: round(x["cost"] * h / x["capacity"], 2) for k, h in x["hours"].items()}
        allocation["idle"] = round(x["cost"] - sum(allocation.values()), 2)
        return True, allocation
    if code == "F05":
        safe = x["cpu_pct"] < 10 and x["days"] >= 14 and bool(x["owner"].strip())
        return safe and not x["critical"] and not x["auto_apply"], "Advisory only"
    if code == "F06":
        ratio = x["spend"] / x["baseline"]
        linked = x["scope"] == x["risky_scope"] and x["minutes_apart"] <= 30
        return not (linked and ratio >= 2), {"multiple": round(ratio, 2), "linked": linked}
    if code == "B01":
        isolated = x["dev"] != x["prod"] and x["private"] and x["logs"]
        return isolated and x["author"] != x["approver"], {"isolated_and_logged": isolated}
    if code == "B02":
        return x["tokenized"] and not x["sad_retained"] and x["restricted"] and x["audited"], "Export review"
    if code == "B03":
        return bool(x["owner"]) and x["review_due_in"] >= 0 and x["dr_test"] and x["exit_plan"], "Supplier gate"
    if code == "B04":
        windows = {}
        peak = 0
        for alias, minute, amount in sorted(x["events"], key=lambda e: e[1]):
            group = windows.setdefault(alias, [])
            group.append((minute, amount))
            group[:] = [(t, v) for t, v in group if minute - t <= x["window"]]
            if len(group) >= 3:
                peak = max(peak, sum(v for _, v in group))
        return peak < 1000, {"peak_in_windows_of_3_or_more": peak}
    if code == "B05":
        return x["restore_min"] <= x["rto"] and x["loss_min"] <= x["rpo"] and x["reconciled"], "RTO, RPO and balance"
    if code == "L01":
        missing = set(x["required"]) - set(x["confirmed"])
        return not missing, {"missing_sources": len(missing)}
    if code == "L02":
        return x["recipient"] in x["members"] and x["label"] == "restricted" and not x["anonymous"], "Document ACL"
    if code == "L03":
        scoped = all(matter in x["allowed"] for matter, _ in x["sources"])
        cited = {ref for _, ref in x["sources"]} == set(x["citations"])
        return scoped and cited and x["reviewed"] and x["cents"] <= x["limit"], {"in_scope": scoped, "cited": cited}
    if code == "L04":
        return x["expired"] and not x["hold"] and len(set(x["approvals"])) >= 2, "Disposal eligibility only"
    if code == "D01":
        return bool(x["owner"]) and x["age"] <= x["max_age"] and x["exception_due_in"] >= 0, "Evidence currency"
    if code == "D02":
        complete = set(x["mapped"]) == set(x["reviewed"])
        return complete and x["verified"] and bool(x["reviewer"]) and x["due_in"] >= 0, {"reconciled": complete}
    if code == "D03":
        ranking = sorted(((s * reach + 2 * (not tagged), name) for name, s, reach, tagged in x["stores"]), reverse=True)
        return ranking[0][0] < 6, ranking
    if code == "D04":
        return not (x["sensitive"] and x["count"] >= 50 and not x["managed"]), "Transfer review"
    if code == "I01":
        expected = ["triage", "preserve", "approve", "contain", "recover", "review"]
        return x["events"] == expected and len(x["custody"]) >= 2, {"stages": len(x["events"])}
    if code == "I02":
        return all(x.values()), {"missing_checks": [key for key in x if not x[key]]}
    if code == "I03":
        pct = 100 * x["blocked"] / x["requests"]
        return x["requests"] >= 100 and pct <= 2 * x["baseline_pct"] and not x["sensitive"], {"blocked_pct": pct}
    if code == "A01":
        caller = x["verified"] and x["audience"] == "research" and x["private"]
        return caller and x["model"] in x["permitted"] and x["quota"] > 0, {"trusted_route": caller}
    if code == "A02":
        approved = x["reviewer"] != x["author"] and bool(x["rollback"])
        return approved and x["quality_pct"] >= 90 and x["high_risks"] == 0, "Release gate"
    raise ValueError("Unknown lab")


def evaluate(code, record):
    lab = LABS[code]
    validate(record, lab["sample"])
    for key, value in record.items():
        if key != "due_in" and not key.endswith("_due_in") and isinstance(value, int) and value < 0:
            raise ValueError("Negative quantity")
        if isinstance(value, str) and not value.strip() and key != "approver":
            raise ValueError("Empty field")
    if code == "B01" and not record["approver"].strip():
        raise ValueError("Missing approval")
    try:
        passed, measure = assess(code, record)
    except (ZeroDivisionError, IndexError) as exc:
        raise ValueError("Invalid sample") from exc
    return dict(id=code, decision="pass" if passed else "review", measure=measure,
                evidence=lab["evidence"], owner=lab["owner"],
                next_step="Retain evidence" if passed else lab["fix"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", choices=[*LABS, "all"])
    parser.add_argument("--review", action="store_true", help="Apply the adverse sample")
    parser.add_argument("--input", type=Path, help="One synthetic JSON record")
    args = parser.parse_args()
    if args.input and (args.review or args.lab == "all"):
        parser.error("Use --input with a single lab and no --review")
    results = []
    for key in LABS if args.lab == "all" else [args.lab]:
        lab = LABS[key]
        data = lab["sample"] | (lab["change"] if args.review else {})
        if args.input:
            data = json.loads(args.input.read_text(encoding="utf8"))
        results.append(evaluate(key, data))
    print(json.dumps(results, indent=2))
    raise SystemExit(int(any(r["decision"] != "pass" for r in results)))
