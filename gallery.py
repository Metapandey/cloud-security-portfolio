"""Build a script-free, offline atlas and evidence for every project."""

import json
import sys
from html import escape
from pathlib import Path

from architecture import DIRECTORY, MAPS, render
from portfolio import ROOT, ensure, export, read, run
from walkthrough import REFERENCE, reference

STYLE = """*{box-sizing:border-box}html{color-scheme:dark}body{margin:auto;max-width:1180px;background:#070f20;color:#f4f8ff;padding:3vw 4vw 9vh;font:17px/1.55 system-ui;overflow-wrap:anywhere}
h1{font-size:clamp(2rem,5vw,3.8rem);line-height:1.04;letter-spacing:-.045em;margin:.35em 0}
p{max-width:75ch;color:#c6d6ef}h2{margin:1.6em 0 .5em}small{font:600 14px monospace;color:#70deff;letter-spacing:.1em}
a{color:#82e6ff;text-underline-offset:4px}nav{display:flex;gap:18px;flex-wrap:wrap;margin:18px 0}
section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:12px}
article,details,aside{padding:18px;background:#102443;border-radius:16px;border:1px solid #284465}
article{display:flex;flex-direction:column;gap:10px}article a:first-of-type{flex:1;font-weight:650;color:#fff;font-size:1.13em}
article:hover,a:focus-visible,details:target{border-color:#66dbff}details{margin:1em 0}summary{cursor:pointer;color:#a1edff}
aside{border-left:4px solid #ffb57b;margin:18px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.5 monospace}
img{width:100%;height:auto;display:block}code{color:#70e9cc}strong{color:#ffbd86}
@media(min-width:760px){.pair{display:grid;grid-template-columns:1fr 1fr;gap:12px}.pair>*{min-width:0}}"""


def page(title, body):
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none';img-src 'self' data:;style-src 'unsafe-inline';base-uri 'none';form-action 'none'">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>{escape(title)} | Local atlas</title><style>{STYLE}</style>
    <main>{body}</main></html>"""


def pretty(value):
    return "<pre>" + escape(json.dumps(value, indent=2, ensure_ascii=False)) + "</pre>"


def compare(dest, code, folder):
    data = read(folder / "sample.json")
    other = read(folder / "exception.json")
    fields = [k for k in data if data[k] != other[k]]
    ensure(fields, code + " has identical inputs")
    body = "<h2>What changed?</h2><p>Only these input fields differ between the two runs. Expand either result to see the full evidence.</p>"
    body += "<div class='pair'>"
    for label, payload, status in [
        ("sample", data, "ready"),
        ("exception", other, "review"),
    ]:
        record, files = run(code, payload)
        ensure(record["status"] == status, code + " unexpected decision")
        slug = code + "-" + label
        export(dest / slug, record, files)
        links = " ".join(
            f'<a href="{slug}/{escape(f)}">{escape(f)}</a>' for f in sorted(files)
        )
        body += f"""<article><small>{label.upper()} / {status.upper()}</small>
        <details><summary>Changed fields</summary>{pretty({k: payload[k] for k in fields})}</details>
        <details><summary>Result</summary>{pretty(record["result"])}</details>
        <a href="{slug}/report.html">Full report</a><a href="{slug}/result.json">Result JSON</a>{links}</article>"""
    return (
        body
        + "</div><h2>Why the second run needs review</h2>"
        + pretty(record["findings"])
    )


def build(dest):
    dest.mkdir(mode=0o700, exist_ok=False)
    groups = {}
    ids = sorted(DIRECTORY)
    for pos, code in enumerate(ids):
        entry = DIRECTORY[code]
        m = {k: escape(v) for k, v in MAPS[code].items()}
        folder = ROOT / entry["path"]
        graphic = render(code)
        ensure(
            graphic == (folder / "architecture.svg").read_text(encoding="utf8"),
            "Map out of date " + code,
        )
        (dest / (code + ".svg")).write_text(graphic, encoding="utf8")
        name = m["title"]
        group = (
            "Reference builds"
            if code in REFERENCE
            else {
                "F": "FinOps",
                "A": "AI governance",
                "B": "Banking",
                "L": "Legal",
                "I": "Incident response",
                "D": "Data protection",
            }.get(code[0], "Local tools")
        )
        groups.setdefault(group, []).append(
            f'<article><small>{code}</small><a href="{code}.html">{name}</a><span>{m["decision"]}</span></article>'
        )
        body = f"""<nav><a href="index.html#item{code}">All projects</a>
        <a href="{ids[pos - 1]}.html">Previous</a><a href="{ids[(pos + 1) % len(ids)]}.html">Next</a></nav>
        <small>{escape(group.upper())} / {code}</small><h1>{name}</h1>
        <p>{m["input"]} + {m["context"]} &rarr; {m["decision"]} &rarr; {m["evidence"]}.</p>
        <a href="{code}.svg"><img src="{code}.svg" alt="Open full map. Review {m["review"]}."></a>
        <aside><strong>Where to check next</strong><br>{m["limit"]}</aside>
        <code>python walkthrough.py {code}</code>"""
        if code in REFERENCE:
            output = reference(code)
            body += (
                "<h2>Reference exercise</h2><p>The result matched the supplied sample. Findings below describe fictional data. This exercise makes no cloud changes.</p><pre>"
                + escape(output)
                + "</pre>"
            )
        else:
            body += compare(dest, code, folder)
        (dest / (code + ".html")).write_text(page(name, body), encoding="utf8")
    nav = "".join(f'<a href="#g{i}">{title}</a>' for i, title in enumerate(groups))
    sections = "".join(
        f'<h2 id="g{i}">{title} / {len(items)}</h2><section>{"".join(items)}</section>'
        for i, (title, items) in enumerate(groups.items())
    )
    for code in ids:
        sections = sections.replace(
            f"<article><small>{code}</small>",
            f'<article id="item{code}"><small>{code}</small>',
        )
    body = f"""<small>AYUSH PANDEY / OFFLINE LAB</small><h1>Architecture atlas</h1>
    <p>83 project maps and 135 local runs. Select a project to inspect its decision, the sample evidence and what still needs independent verification.</p>
    <nav>{nav}</nav>{sections}"""
    (dest / "index.html").write_text(page("Architecture atlas", body), encoding="utf8")
    print(dest / "index.html")


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else ".local-output"))
