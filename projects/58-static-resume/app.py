from html import escape
from urllib.parse import urlsplit

from portfolio import result


def execute(x):
    link = urlsplit(x["website"])
    if (
        link.scheme != "https"
        or not link.hostname
        or link.username
        or link.password
        or "\\" in x["website"]
    ):
        return result({}, ["Use a public HTTPS URL"])
    name = escape(x["name"])
    rows = "".join(
        "<section><h2>"
        + escape(r["team"])
        + "</h2><p>"
        + escape(r["work"])
        + "</p></section>"
        for r in x["experience"]
    )
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'"><title>{name}</title>
    <style>body{{max-width:720px;margin:7vw auto;padding:1rem;background:#081933;color:#eff7ff;font:18px/1.55 system-ui}}h1{{font-size:clamp(36px,8vw,72px);line-height:1}}section{{border-top:1px solid #477089;margin:2em 0}}a,h2{{color:#70e6ff}}@media print{{body,h2,a{{color:black;background:white}}}}</style>
    <main><h1>{name}</h1><p>{escape(x["role"])}</p>{rows}<a href="{escape(x["website"])}" rel="noreferrer">Portfolio</a></main></html>"""
    return result({"sections": len(x["experience"])}, **{"index.html": page})
