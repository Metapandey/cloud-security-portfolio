"""Extractive retrieval over a pre-authorized in-memory corpus."""

import math
import re
from collections import Counter

from portfolio import bounded, ensure, unique


def words(t):
    return [
        w
        for w in re.findall(r"\w+", t.casefold())
        if len(w) > 1
        and w
        not in {
            "the",
            "of",
            "is",
            "to",
            "an",
            "do",
            "and",
            "in",
            "on",
            "for",
            "who",
            "what",
            "how",
            "does",
            "are",
            "can",
            "with",
        }
    ]


def rank(question, docs, groups, limit):
    bounded(limit, 1, 20)
    ensure(isinstance(question, str) and 0 < len(question) <= 1024, "Query")
    query = set(words(question))
    rows = []
    frequencies = Counter()
    for key, d in unique(docs).items():
        if not set(d["groups"]).intersection(groups):
            continue
        for sentence in re.split(r"(?<=[.!?])\s+|\n+", d["text"]):
            terms = Counter(words(sentence))
            if terms:
                frequencies.update(terms.keys())
                rows.append((key, sentence, terms))
    matches = []
    for key, text, terms in rows:
        score = sum(
            (1 + math.log(terms[t])) * math.log(1 + len(rows) / frequencies[t])
            for t in sorted(query & terms.keys())
        ) / math.sqrt(terms.total())
        if score:
            matches.append({"id": key, "quote": text, "score": round(score, 5)})
    return sorted(matches, key=lambda r: (-r["score"], r["id"]))[:limit]
