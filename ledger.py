"""Deterministic integer apportionment without floating point rounding."""

from portfolio import bounded


def allocate(total, weights):
    denom = bounded(sum(weights.values()), 1, 10**16)
    raw = {k: divmod(total * v, denom) for k, v in weights.items()}
    amounts = {k: q for k, (q, r) in raw.items()}
    for name in sorted(raw, key=lambda k: (-raw[k][1], k))[
        : total - sum(amounts.values())
    ]:
        amounts[name] += 1
    return amounts
