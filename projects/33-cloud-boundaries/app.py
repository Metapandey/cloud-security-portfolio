from collections import defaultdict, deque

from portfolio import ensure, result


def execute(x):
    graph = defaultdict(set)
    for edge in x["edges"]:
        graph[edge["src"]].add(edge["dst"])
    ensure(
        not set(x["controls"]) & set(x["protected"] + x["entry"]), "Boundary overlap"
    )
    todo = deque((a, False, [a]) for a in x["entry"])
    seen = set()
    witness = {}
    reachable = set()
    while todo:
        node, passed, path = todo.popleft()
        if (node, passed) in seen:
            continue
        seen.add((node, passed))
        if node in x["protected"]:
            reachable.add(node)
            if not passed:
                witness[node] = path
        for n in sorted(graph[node]):
            todo.append((n, passed or n in x["controls"], path + [n]))
    missing = sorted(set(x["protected"]) - reachable)
    return result(
        {"bypass_paths": witness, "unreachable": missing}, sorted(witness) + missing
    )
