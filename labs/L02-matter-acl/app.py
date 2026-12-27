import json

from portfolio import result, unique


def execute(x):
    matters = unique(x["matters"])
    actions = {}
    for name, d in unique(x["documents"]).items():
        matter = matters.get(d["matter"])
        extra = sorted(set(d["readers"]) - set(matter["members"] if matter else []))
        if extra or not matter or d["anonymous"] or d["label"] != "restricted":
            actions[name] = {
                "remove": extra,
                "disable_link": d["anonymous"],
                "verify_label": d["label"] != "restricted",
                "unmapped": not matter,
            }
    return result(
        {"documents": len(x["documents"]), "action_count": len(actions)},
        actions,
        **{"removals.json": json.dumps(actions)},
    )
