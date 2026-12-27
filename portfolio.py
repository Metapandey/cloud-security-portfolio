"""Local execution, input contracts and evidence export for portfolio projects."""

import argparse
import csv
import html
import importlib.util
import io
import json
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def ensure(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique(rows, field="id"):
    values = {row[field]: row for row in rows}
    ensure(len(values) == len(rows), f"Duplicate {field}")
    return values


def bounded(value, minimum=0, maximum=10**12):
    ensure(
        type(value) is int and minimum <= value <= maximum,
        "Number outside allowed range",
    )
    return value


def obj(pairs):
    ensure(len(dict(pairs)) == len(pairs), "Duplicate JSON key")
    return dict(pairs)


def invalid_constant(value):
    raise ValueError("Non-finite number")


def read(path):
    with path.open("rb") as file:
        data = file.read(2_000_001)
    ensure(len(data) <= 2_000_000, "Input limit is 2 MB")
    return json.loads(
        data.decode("utf-8-sig"), object_pairs_hook=obj, parse_constant=invalid_constant
    )


def validate(x, template, field="input"):
    """Fixed object shapes, variable-length record lists, integer quantities."""
    ensure(type(x) is type(template), f"Wrong type for {field}")
    if isinstance(x, dict):
        ensure(x.keys() == template.keys(), f"Missing or unexpected fields in {field}")
        for k in template:
            validate(x[k], template[k], k)
    elif isinstance(x, list):
        ensure(len(x) <= 2500, "Too many records")
        for value in x:
            validate(value, template[0] if template else "string", field)
    elif type(x) is int:
        bounded(x)
    elif isinstance(x, str):
        ensure(
            x.strip() and len(x) <= 65536 and "\x00" not in x,
            f"Invalid text for {field}",
        )
        x.encode("utf8")


def import_rows(folder, payload, bindings):
    """Replace arrays with literal CSV data. Never follow references inside rows."""
    contract = read(folder / "sample.json")
    used = set()
    for binding in bindings:
        key, sep, name = binding.partition("=")
        ensure(sep and key not in used and key in contract, "Invalid table")
        used.add(key)
        template = contract[key]
        ensure(
            isinstance(template, list) and template and isinstance(template[0], dict),
            "Expected records",
        )
        with Path(name).open("rb") as f:
            content = f.read(2000001)
        ensure(len(content) <= 2000000, "CSV exceeds limit")
        reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")), strict=True)
        columns = reader.fieldnames or []
        ensure(
            len(set(columns)) == len(columns) and set(columns) == template[0].keys(),
            "CSV columns",
        )
        rows = []
        for row in reader:
            ensure(None not in row and None not in row.values(), "CSV row")
            for field, value in row.items():
                if type(template[0][field]) is not str:
                    row[field] = json.loads(
                        value, object_pairs_hook=obj, parse_constant=invalid_constant
                    )
            rows.append(row)
            ensure(len(rows) <= 2500, "Too many rows")
        payload[key] = rows
    return payload


def load(code):
    registry = read(ROOT / "local-projects.json")
    ensure(code in registry, "Unknown project. Use --list")
    folder = ROOT / registry[code]["path"]
    spec = importlib.util.spec_from_file_location("local_" + code, folder / "app.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return folder, module


def run(code, payload):
    folder, app = load(code)
    contract = read(folder / "sample.json")
    validate(payload, contract)
    for k, value in payload.items():
        if type(value) is list and contract[k]:
            ensure(value, f"Empty {k}")
    data, findings, artifacts = app.execute(payload)
    return {
        "project": code,
        "status": "review" if findings else "ready",
        "findings": findings,
        "result": data,
    }, artifacts


def result(data, findings=(), **artifacts):
    return data, list(findings), artifacts


def table(value):
    if isinstance(value, list):
        return (
            "<ol>" + "".join("<li>" + table(row) + "</li>" for row in value) + "</ol>"
        )
    if isinstance(value, dict):
        return (
            "<table>"
            + "".join(
                "<tr><th>" + html.escape(str(k)) + "</th><td>" + table(v) + "</td></tr>"
                for k, v in value.items()
            )
            + "</table>"
        )
    return html.escape(str(value))


def export(destination, record, artifacts):
    ensure(
        not destination.exists() and not destination.is_symlink(),
        "Choose a new output folder",
    )
    base = Path(tempfile.mkdtemp(dir=destination.parent))
    try:
        title = html.escape(
            read(ROOT / "local-projects.json")[record["project"]]["title"]
        )
        report = (
            """<!doctype html><html lang="en"><meta charset="utf-8">
        <meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';base-uri 'none'">
        <meta name="viewport" content="width=device-width,initial-scale=1">
        <title>Offline project report</title><style>
        body{background:#061630;color:#edf7ff;margin:5vw auto;max-width:960px;padding:0 4vw;font:16px/1.6 system-ui;overflow-wrap:anywhere}
        h1{line-height:1.1}table{border-collapse:collapse;width:100%}
        th,td{text-align:left;vertical-align:top;padding:8px;border-bottom:1px solid #305171}
        th,small{color:#6ae5ff}ol{margin:0;padding-left:1.3em}li{margin-bottom:10px}
        @media(max-width:600px){th,td{display:block;padding:4px}}
        </style><small>LOCAL REPORT / """
            + record["project"]
            + "</small><h1>"
            + title
            + "</h1>"
            + table(record)
            + "</html>"
        )
        ensure(
            not {"report.html", "result.json"}.intersection(artifacts),
            "Reserved report filename",
        )
        files = {
            "report.html": report,
            "result.json": json.dumps(record, indent=2) + "\n",
            **artifacts,
        }
        for name, content in files.items():
            ensure(re.fullmatch(r"[a-z0-9_-]+\.[a-z0-9]+", name), "Invalid filename")
            (base / name).write_bytes(
                content if isinstance(content, bytes) else content.encode()
            )
        # Windows indexers can briefly hold a new directory open.
        for attempt in range(7):
            try:
                base.rename(destination)
                break
            except PermissionError:
                if sys.platform != "win32" or destination.exists() or attempt == 6:
                    raise
                time.sleep(0.05 * 2**attempt)
    except BaseException:
        shutil.rmtree(base, ignore_errors=True)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", nargs="?")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--rows", action="append", default=[], metavar="FIELD=FILE.csv")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--input", type=Path)
    group.add_argument("--exception", action="store_true")
    args = parser.parse_args()
    if args.list:
        for key, entry in read(ROOT / "local-projects.json").items():
            print(key, entry["title"])
        return 0
    if not args.project:
        parser.error("Choose a project or --list")
    try:
        code = args.project.upper()
        folder, _ = load(code)
        payload = read(
            args.input
            or folder / ("exception.json" if args.exception else "sample.json")
        )
        if args.rows:
            ensure(
                args.input and type(payload) is dict,
                "CSV requires explicit configuration",
            )
            payload = import_rows(folder, payload, args.rows)
        record, artifacts = run(code, payload)
        if args.out:
            export(args.out, record, artifacts)
        print(json.dumps(record, indent=2))
        return int(bool(record["findings"]))
    except (
        csv.Error,
        ValueError,
        KeyError,
        TypeError,
        OSError,
        ArithmeticError,
        RecursionError,
        ImportError,
        IndexError,
    ) as err:
        print(
            "Could not process the input. Check the contract, dependencies and destination.",
            type(err).__name__,
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    sys.modules["portfolio"] = sys.modules[__name__]
    raise SystemExit(main())
