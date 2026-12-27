from portfolio import result
from retrieval import rank


def execute(x):
    hits = rank(x["question"], x["documents"], x["groups"], x["limit"])
    answer = " ".join(f"{h['quote']} [{h['id']}]" for h in hits)
    return result(
        {
            "answer": answer or None,
            "sources": list(dict.fromkeys(h["id"] for h in hits)),
        },
        [] if hits else ["No authorized supporting passage"],
    )
