"""Package both reproducible outcomes of every local project for offline review."""

import sys
from html import escape
from pathlib import Path

from portfolio import ROOT, ensure, export, read, run


def build(dest):
    dest.mkdir(mode=0o700, exist_ok=False)
    groups = {}
    for code, entry in read(ROOT / "local-projects.json").items():
        group = {
            "F": "FinOps",
            "A": "AI governance",
            "B": "Banking",
            "L": "Legal",
            "I": "Incident response",
            "D": "Data protection",
        }.get(code[0])
        if not group:
            group = "Cloud and security" if int(code) < 44 else "AI and applications"
        links = []
        for name, status in [("sample", "ready"), ("exception", "review")]:
            data = read(ROOT / entry["path"] / (name + ".json"))
            record, files = run(code, data)
            ensure(record["status"] == status, code + " unexpected decision")
            slug = code + "-" + name
            export(dest / slug, record, files)
            links.append(f'<a href="{slug}/report.html">{name.title()} report</a>')
        groups.setdefault(group, []).append(
            f"<article><small>{code}</small><h3>{escape(entry['title'])}</h3>{' '.join(links)}</article>"
        )
    body = "".join(
        f'<section id="g{i}"><h2>{g}</h2><div>{"".join(items)}</div></section>'
        for i, (g, items) in enumerate(groups.items())
    )
    nav = "".join(f'<a href="#g{i}">{g}</a>' for i, g in enumerate(groups))
    (dest / "index.html").write_text(
        """<!doctype html><html lang="en"><meta charset="utf-8">
    <title>Ayush Pandey | Local project gallery</title>
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline';base-uri 'none'">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <style>body{margin:4vw auto;max-width:1120px;background:#05142c;color:#f6fbff;padding:0 4vw 10vh;font:16px/1.55 system-ui}
    h1{font-size:clamp(2.3rem,6vw,4.5rem);letter-spacing:-.05em;line-height:1;margin:.35em 0}
    h2{margin-top:2em}h3{margin:.4em 0 1em;flex:1}small{font:bold 14px monospace;color:#80edff}
    a{color:#77ddff;margin-right:14px;text-underline-offset:4px}nav{display:flex;flex-wrap:wrap;gap:10px}
    div{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:14px}
    article{display:flex;flex-direction:column;background:#0d2547;padding:18px;border-radius:14px;border:1px solid #234b73}article a{padding:.3em 0}article a+a{color:#ffcf82}
    </style><main><small>AYUSH PANDEY / OFFLINE PORTFOLIO</small><h1>52 working examples</h1>
    <p>Each pair runs the same implementation on two synthetic inputs. Open the exception report to see what needs review. All reports and supporting files are local.</p>
    <nav>"""
        + nav
        + "</nav>"
        + body
        + "</main></html>",
        encoding="utf8",
    )
    print(dest / "index.html")


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else ".local-output"))
