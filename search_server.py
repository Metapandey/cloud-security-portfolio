"""Single-principal local search over newline-delimited JSON-RPC."""

import json
import sys
from pathlib import Path

from portfolio import ensure, load, obj, read, validate
from retrieval import rank

VERSION = "2025-06-18"
TOOL = {
    "name": "search",
    "description": "Return authorized passages with document IDs.",
    "inputSchema": {
        "type": "object",
        "properties": {"query": {"type": "string", "minLength": 1, "maxLength": 1024}},
        "required": ["query"],
        "additionalProperties": False,
    },
}


def serve(config, stream, output):
    state = "new"
    for line in stream:
        ident = None
        try:
            ensure(len(line) <= 65536, "Large request")
            msg = json.loads(line, object_pairs_hook=obj)
            ensure(isinstance(msg, dict) and msg.get("jsonrpc") == "2.0", "Envelope")
            ident = msg.get("id")
            method = msg["method"]
            params = msg.get("params", {})
            ensure(isinstance(params, dict), "Parameters")
            if ident is None:
                if method == "notifications/initialized" and state == "sent":
                    state = "ready"
                continue
            ensure(type(ident) in (str, int), "ID")
            if method == "initialize" and state == "new":
                data = {
                    "protocolVersion": VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "scoped-search", "version": "1.0.0"},
                }
                state = "sent"
            elif method == "ping":
                data = {}
            elif state != "ready":
                raise ValueError()
            elif method == "tools/list":
                data = {"tools": [TOOL]}
            elif method == "tools/call":
                ensure(
                    params.keys() == {"name", "arguments"}
                    and params["name"] == "search",
                    "Tool",
                )
                args = params["arguments"]
                ensure(isinstance(args, dict) and args.keys() == {"query"}, "Arguments")
                hits = rank(
                    args["query"],
                    config["documents"],
                    config["groups"],
                    config["limit"],
                )
                data = {
                    "content": [{"type": "text", "text": json.dumps(hits)}],
                    "isError": False,
                }
            else:
                raise KeyError()
            reply = {"result": data}
        except (TypeError, ValueError, KeyError, RecursionError) as err:
            number = (
                -32700
                if isinstance(err, json.JSONDecodeError)
                else (-32601 if isinstance(err, KeyError) else -32602)
            )
            reply = {
                "error": {"code": number, "message": "Unsupported or invalid request"}
            }
        print(
            json.dumps(dict(jsonrpc="2.0", id=ident, **reply)), file=output, flush=True
        )


def main(path):
    config = read(Path(path))
    folder, _ = load("52")
    validate(config, read(folder / "sample.json"))
    serve(config, sys.stdin, sys.stdout)


if __name__ == "__main__":
    main(sys.argv[1])
