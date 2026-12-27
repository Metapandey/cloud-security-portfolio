from portfolio import ensure, result, unique


def execute(x):
    ensure(len(x["tasks"]) <= 500, "Task limit")
    waiting = unique(x["tasks"])
    released = set()
    waves = []
    for t in waiting.values():
        ensure(set(t["needs"]) <= waiting.keys(), "Unknown dependency")
    while waiting:
        wave = sorted(
            k
            for k, t in waiting.items()
            if set(t["needs"]) <= released
            and t["tested"]
            and t["builder"] != t["reviewer"]
        )
        if not wave:
            break
        waves.append(wave)
        for key in wave:
            waiting.pop(key)
        released.update(wave)
    blocks = {
        k: {
            "waiting_for": sorted(set(t["needs"]) - released),
            "test": t["tested"],
            "independent": t["builder"] != t["reviewer"],
        }
        for k, t in waiting.items()
    }
    return result({"waves": waves, "hold": blocks}, blocks)
