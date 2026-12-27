from portfolio import result
from retrieval import rank


def execute(x):
    hits = rank(x["question"], x["documents"], x["groups"], x["limit"])
    return result({"hits": hits}, [] if hits else ["No visible results"])
