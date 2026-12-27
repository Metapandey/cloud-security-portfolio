from portfolio import bounded, ensure, result
from retrieval import rank


def execute(x):
    limit = bounded(x["limit"], 1, 2048)
    request = {
        "model": x["deployment"],
        "messages": [
            {"role": "system", "content": "Return one verbatim supporting passage."},
            {"role": "user", "content": x["question"] + "\n" + x["source"]},
        ],
        "max_completion_tokens": limit,
    }
    if x["mode"] == "local":
        hits = rank(
            x["question"],
            [{"id": "source", "text": x["source"], "groups": ["local"]}],
            ["local"],
            1,
        )
        answer = hits[0]["quote"] if hits else ""
    else:
        ensure(
            x["mode"] == "recorded" and len(x["completion"]["choices"]) == 1,
            "Mode or choices",
        )
        choice = x["completion"]["choices"][0]
        ensure(choice["message"]["role"] == "assistant", "Unexpected role")
        answer = (
            choice["message"]["content"] if choice["finish_reason"] == "stop" else ""
        )
    supported = bool(answer and answer in x["source"] and len(answer.split()) <= limit)
    return result(
        {
            "deployment": request["model"],
            "messages": len(request["messages"]),
            "output_cap": limit,
            "answer": answer if supported else None,
        },
        [] if supported else ["Unsupported, truncated or oversized completion"],
    )
