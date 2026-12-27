from portfolio import result
from retrieval import rank


def execute(x):
    pages = [
        {"id": str(i), "groups": ["reader"], "text": t}
        for i, t in enumerate(x["pages"], 1)
    ]
    hits = rank(x["question"], pages, ["reader"], 3)
    return result(
        [{"page": int(h["id"]), "passage": h["quote"]} for h in hits],
        [] if hits else ["No supporting passage"],
    )
