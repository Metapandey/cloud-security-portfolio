"""Render the portfolio's static, self-contained SVG maps. No remote assets."""

from html import escape

from portfolio import ROOT, read
from walkthrough import LOCAL, REFERENCE

MAPS = read(ROOT / "docs/architecture.json")
DIRECTORY = REFERENCE | LOCAL
GLYPHS = {
    "access": "M0 -30 L25 -20 V-3 Q25 18 0 31 Q-25 18 -25 -3 V-20Z M-11 0L-2 9L13 -9",
    "network": "M-19 11L-4 -15 M4 -15L19 11 M-14 18H14 M-7 -29H7V-15H-7Z M-28 11H-14V25H-28Z M14 11H28V25H14Z",
    "compute": "M-19 -19H19V19H-19Z M-8 -8H8V8H-8Z M-10 -27V-19 M0 -27V-19 M10 -27V-19 M-10 27V19 M0 27V19 M10 27V19 M-27 -10H-19 M-27 0H-19 M-27 10H-19 M27 -10H19 M27 0H19 M27 10H19",
    "cost": "M-26 24H26 M-20 13V2 M-3 13V-7 M14 13V-16 M-26 -9L-13 -20L-3 -14L20 -28 M7 -28H20V-17",
    "signal": "M-30 0H-19L-11 -21L0 24L10 -12L17 0H30",
    "record": "M-20 -26H9L21 -14V26H-20Z M9 -26V-14H21 M-11 -6H11 M-11 4H11 M-11 14H3",
    "store": "M-22 -16C-22 -29 22 -29 22 -16S-22 -3 -22 -16V15C-22 28 22 28 22 15V-16 M-22 0C-22 13 22 13 22 0",
    "rules": "M-24 -17H-15 M-3 -17H24 M-24 0H4 M16 0H24 M-24 17H-13 M-1 17H24 M-15 -23H-3V-11H-15Z M4 -6H16V6H4Z M-13 11H-1V23H-13Z",
    "result": "M-24 -17H-12L-6 -24H24V22H-24Z M-11 1L-3 10L13 -6",
    "alert": "M0 -26L27 21H-27Z M0 -8V5 M0 13V14",
    "ai": "M0 -12L11 -6V6L0 12L-11 6V-6Z M-11 -6L-23 -13V-22 M11 -6L23 -13V-22 M-11 6L-23 13V22 M11 6L23 13V22 M0 -12V-27 M0 12V27",
}
CLASSES = {
    "network": "06 07 33 40 41 43 49 57 B01",
    "cost": "13 45 55 56 F01 F02 F03 F04 F05 F06 B04",
    "signal": "08 12 24 34 38 47 B05 D04 I01 I02 I03",
    "store": "03 15 31 53 59 B02 D03",
    "record": "25 26 27 28 29 30 35 37 58 B03 D01 D02 L01 L02 L04",
    "compute": "02 04 05 09 10 11 14 32 36 39 54",
    "ai": "44 46 48 50 51 52 L03 A01 A02",
}
COLORS = {
    "cost": "#fac272",
    "access": "#ae9bff",
    "network": "#54dfff",
    "ai": "#ee9cfa",
    "record": "#75d5ff",
    "compute": "#66f0cc",
    "store": "#9cbaff",
    "signal": "#ff9f89",
}


def render(code):
    data = MAPS[code]
    kind = next((k for k, ids in CLASSES.items() if code in ids.split()), "access")
    accent = COLORS[kind]
    cyan, green, orange = "#6ad9fe", "#6ce5bc", "#ffb57b"
    white = "#f5f9ff"

    def text(
        x, y, content, size=23, fill=white, weight=600, anchor="middle", spacing=0
    ):
        return f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{weight}" letter-spacing="{spacing}" text-anchor="{anchor}">{escape(content)}</text>'

    def tile(x, y, color, icon, scale=1):
        return f'''<g transform="translate({x} {y}) scale({scale})">
        <ellipse cy="37" rx="106" ry="42" fill="url(#glow)"/>
        <g stroke="{color}" stroke-linejoin="round">
        <path d="M-81 15L0 56L81 15L0 -26Z" stroke-dasharray="4 5" fill="none" opacity=".7"/>
        <path d="M-68 2V16L0 50V36Z" fill="#163454"/><path d="M0 36V50L68 16V2Z" fill="#102138"/>
        <path d="M-68 2L0 36L68 2L0 -32Z" fill="#183a58"/>
        <path d="M-49 0L0 25L49 0L0 -25Z" fill="{color}" opacity=".32"/>
        <path d="M-54 16L-24 31M-16 35L-9 38" stroke-width="3"/>
        <path d="M-34 -3L0 14L34 -3V-48L0 -65L-34 -48Z" fill="#112741" stroke-width="1.6"/>
        <path d="M-34 -48L0 -65L34 -48L0 -31Z" fill="{color}" opacity=".55"/>
        <path d="M-34 -48L0 -31V14L-34 -3Z" fill="{color}" opacity=".22"/>
        <path d="M8 -24L24 -32M8 -16L24 -24M8 -8L24 -16" stroke-width="3"/>
        <circle cy="-62" r="36" stroke-width="2" fill="#0c203b"/>
        <path d="{GLYPHS[icon]}" transform="translate(0 -62) scale(.82)" fill="none" stroke-width="4" stroke-linecap="round"/>
        </g></g>'''

    def route(path, color, x, y, dotted=False):
        dash = 'stroke-dasharray="9 7"' if dotted else ""
        return f'''<path d="{path}" stroke="#172f4d" stroke-width="11" fill="none"/>
        <path d="{path}" stroke="{color}" stroke-width="3" {dash} fill="none"/>
        <path d="M{x - 15} {y - 8}l16 8 -16 8Z" fill="{color}"/>'''

    parts = [
        f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="598" viewBox="0 0 1200 598" role="img" aria-labelledby="title description">
    <title id="title">{escape(code + " / " + data["title"])}</title>
    <desc id="description">{escape(" + ".join([data["input"], data["context"]]) + " to " + data["decision"] + ". Evidence includes " + data["evidence"] + ". Review " + data["review"] + ".")}</desc>
    <defs><radialGradient id="glow"><stop stop-color="{accent}" stop-opacity=".28"/><stop offset="1" stop-color="{accent}" stop-opacity="0"/></radialGradient>
    <linearGradient id="back" x2="1" y2="1"><stop stop-color="#102748"/><stop offset="1" stop-color="#060f21"/></linearGradient>
    <pattern id="grid" width="60" height="30" patternUnits="userSpaceOnUse"><path d="M0 0L60 30M60 0L0 30" stroke="#7eb7ec" opacity=".09"/></pattern></defs>
    <rect width="1200" height="598" rx="24" fill="url(#back)"/>
    <rect y="100" width="1200" height="432" fill="url(#grid)"/>
    <path d="M36 99H1164M36 533H1164" stroke="#344865"/>
    <g font-family="Segoe UI,Arial,sans-serif">
    <rect x="36" y="24" width="76" height="52" rx="13" fill="{accent}"/>''',
        text(74, 59, code, 24, "#071428", 700),
        text(134, 61, data["title"], 34, white, 700, "start"),
        text(1160, 56, "AYUSH PANDEY   /   SYSTEM MAP", 15, "#9db9d7", 600, "end", 1.5),
        '<ellipse cx="600" cy="316" rx="280" ry="210" fill="url(#glow)"/>',
        route("M253 219H328L469 302H515", cyan, 515, 302),
        route("M253 422H328L469 338H515", cyan, 515, 338),
        route("M684 302H731L872 219H948", green, 948, 219),
        route("M684 338H731L872 422H948", orange, 948, 422, True),
        tile(186, 219, cyan, "store" if kind != "store" else "record", 0.85),
        tile(186, 422, cyan, "rules", 0.85),
        tile(600, 314, accent, kind, 1.26),
        tile(1014, 219, green, "result", 0.85),
        tile(1014, 422, orange, "alert", 0.85),
        text(186, 298, data["input"], 21),
        text(186, 501, data["context"], 21),
        text(600, 421, data["decision"], 25),
        text(1014, 298, data["evidence"], 21),
        text(1014, 501, data["review"], 21),
        text(600, 153, "CONTROL LOGIC", 15, accent, 700, "middle", 2.5),
        text(42, 574, "01    INPUTS", 16, cyan, 700, "start", 2),
        text(433, 574, "02    LOCAL EXERCISE", 16, accent, 700, "start", 2),
        text(793, 574, "03    EVIDENCE", 16, green, 700, "start", 2),
        text(1146, 574, "REVIEW", 16, orange, 700, "end", 2),
        "</g></svg>\n",
    ]
    return "".join(parts)


if __name__ == "__main__":
    for key, entry in DIRECTORY.items():
        (ROOT / entry["path"] / "architecture.svg").write_text(
            render(key), encoding="utf8"
        )
