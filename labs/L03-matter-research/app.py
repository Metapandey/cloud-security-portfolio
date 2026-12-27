from portfolio import result, unique
from retrieval import rank


def execute(x):
    if x["matter"] not in x["allowed"]:
        return result({}, ["No authorized source"])
    scope = unique([d for d in x["documents"] if d["matter"] == x["matter"]])
    hits = rank(
        x["question"],
        [dict(**d, groups=["matter"]) for d in scope.values()],
        ["matter"],
        5,
    )
    if not hits:
        return result({}, ["No authorized source"])
    refs = sorted({h["id"] for h in hits})
    cost = sum(scope[k]["price"] for k in refs)
    issues = []
    if not set(refs) <= set(x["reviewed"]):
        issues.append("Citation review")
    if cost > x["limit"]:
        issues.append("Matter budget")
    draft = "\n".join(f"{h['quote']} [{h['id']}]" for h in hits)
    return result(
        {"cost_cents": cost, "references": refs},
        issues,
        **({} if issues else {"draft.txt": draft}),
    )
