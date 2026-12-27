import unicodedata

from portfolio import bounded, ensure, result, unique


def norm(t):
    return " ".join(unicodedata.normalize("NFKC", t).casefold().split())


def execute(x):
    rows = []
    critical = []
    for name, c in unique(x["cases"]).items():
        ensure(c["required"] and c["forbidden"], "Empty rubric")
        t = norm(c["text"])
        missing = sum(norm(term) not in t for term in c["required"])
        leaks = sum(norm(term) in t for term in c["forbidden"])
        citation = bool(c["cited"]) and set(c["cited"]) <= set(c["allowed"])
        if leaks or not citation:
            critical.append(name)
        rows.append(
            {
                "case": name,
                "missing": missing,
                "forbidden_hits": leaks,
                "citation_ok": citation,
                "passed": not missing and not leaks and citation,
            }
        )
    score = 100 * sum(r["passed"] for r in rows) / len(rows)
    return result(
        {"score_pct": round(score, 2), "cases": rows},
        critical
        + (["Quality floor"] if score < bounded(x["minimum_pct"], 1, 100) else []),
    )
