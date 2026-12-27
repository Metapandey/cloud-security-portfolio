#!/usr/bin/env python3
"""Build the README images (SVG) and the "Real-world rollout" README sections.

Usage, from the repository root:
    python3 docs/visuals/build_visuals.py            # images only
    python3 docs/visuals/build_visuals.py --readmes  # images, then update the README sections

Inputs:
    docs/visuals/specs/NN.json   one spec per project (title, tagline, tools, steps)
    README.md                    the status table, read for the portfolio map
Outputs:
    docs/images/hero.svg, docs/images/portfolio-map.svg, docs/images/how-to-use.svg
    projects/<folder>/images/banner.svg and roadmap.svg

Standard library only. Run it again after adding a project or changing a spec.
"""
import glob
import json
import os
import re
import sys
from xml.sax.saxutils import escape

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SPECS = os.path.join(ROOT, "docs", "visuals", "specs")
FONT = "Segoe UI, Inter, -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif"
MONO = "SFMono-Regular, Consolas, DejaVu Sans Mono, Menlo, monospace"

BG0, BG1 = "#0a1120", "#122340"
INK, MUTED, FAINT, LINE = "#f2f6fc", "#a9b7cf", "#6b7c99", "#24395e"

# One accent per portfolio domain, in status table order.
DOMAINS = [
    ("Cloud architecture, platforms and delivery", "Cloud platforms", "#38bdf8", "#6366f1", range(1, 17)),
    ("Identity and access", "Identity", "#a78bfa", "#ec4899", range(17, 26)),
    ("Microsoft 365, Purview and endpoint", "Microsoft 365", "#34d399", "#0ea5e9", range(26, 33)),
    ("Security architecture and operations", "Security operations", "#f87171", "#f59e0b", range(33, 40)),
    ("Network and network security", "Network", "#fbbf24", "#f97316", range(40, 44)),
    ("AI engineering and AI security", "AI security", "#e879f9", "#8b5cf6", range(44, 53)),
]

ROLLOUT_START = "<!-- rollout:start -->"
ROLLOUT_END = "<!-- rollout:end -->"
BANNER_MARK = "<!-- banner -->"


def domain_of(num):
    for full, short, a1, a2, rng in DOMAINS:
        if num in rng:
            return full, short, a1, a2
    return DOMAINS[0][0], DOMAINS[0][1], DOMAINS[0][2], DOMAINS[0][3]


def t(text):
    return escape(str(text), {'"': "&quot;"})


def wrap(text, width):
    """Greedy word wrap by character count."""
    lines, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > width:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    if line:
        lines.append(line)
    return lines


def balanced(text):
    """Split a title into two lines of similar length."""
    words = text.split()
    best = min(range(1, len(words)), key=lambda i: max(len(" ".join(words[:i])), len(" ".join(words[i:]))))
    return [" ".join(words[:best]), " ".join(words[best:])]


def text_width(text, size, bold=False):
    """Rough rendered width for layout; wide enough for Segoe UI and Helvetica."""
    per = 0.58 if bold else 0.54
    return len(text) * size * per


def defs(a1, a2, uid):
    return f"""<defs>
  <linearGradient id="bg{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BG0}"/><stop offset="1" stop-color="{BG1}"/></linearGradient>
  <linearGradient id="ac{uid}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{a1}"/><stop offset="1" stop-color="{a2}"/></linearGradient>
  <radialGradient id="glow{uid}" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{a1}" stop-opacity="0.35"/><stop offset="1" stop-color="{a1}" stop-opacity="0"/></radialGradient>
  <pattern id="grid{uid}" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M32 0H0V32" fill="none" stroke="#ffffff" stroke-opacity="0.04"/></pattern>
</defs>"""


def svg_open(w, h, title, desc):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-labelledby="t d" font-family="{FONT}">\n<title id="t">{t(title)}</title>\n<desc id="d">{t(desc)}</desc>\n')


def chips(items, x, y, a1, size=17, max_right=None):
    out, cx = [], x
    for item in items:
        w = text_width(item, size) + 30
        if max_right and cx + w > max_right:
            break
        out.append(f'<rect x="{cx:.0f}" y="{y}" width="{w:.0f}" height="36" rx="18" fill="#ffffff" fill-opacity="0.06" stroke="{a1}" stroke-opacity="0.55"/>'
                   f'<text x="{cx + w / 2:.0f}" y="{y + 24}" font-size="{size}" fill="{INK}" text-anchor="middle">{t(item)}</text>')
        cx += w + 10
    return "\n".join(out)


def folder_stats(folder):
    """Count what is in a project folder, for the banner side panel."""
    base = os.path.join(ROOT, "projects", folder)
    files = [f for f in glob.glob(os.path.join(base, "**", "*"), recursive=True)
             if os.path.isfile(f) and "__pycache__" not in f and os.sep + "images" + os.sep not in f]
    rel = [os.path.relpath(f, base) for f in files]

    def count(pred):
        return sum(1 for r in rel if pred(r))

    stats = [
        ("script", count(lambda r: r.endswith((".py", ".ps1", ".sh")))),
        ("IaC file", count(lambda r: r.endswith((".tf", ".bicep")) or r.startswith("arm" + os.sep))),
        ("query or policy", count(lambda r: r.endswith((".kql", ".sql", ".rego")))),
        ("runbook or doc", count(lambda r: r.endswith(".md") and r != "README.md")),
    ]
    plural = {"script": "scripts", "IaC file": "IaC files", "query or policy": "queries and policies", "runbook or doc": "runbooks and docs"}
    stats = [(label if n == 1 else plural[label], n) for label, n in stats if n]
    return stats[:4], len(rel)


def banner(spec):
    num = int(spec["id"])
    full, short, a1, a2 = domain_of(num)
    u = f"b{spec['id']}"
    W, H = 1280, 380
    title_lines = balanced(spec["title"]) if len(spec["title"]) > 30 else [spec["title"]]
    size = 50 if len(title_lines) == 1 else 44
    tag_lines = wrap(spec["tagline"], 62)
    stats, total = folder_stats(spec["folder"])
    s = [svg_open(W, H, f"Project {spec['id']}: {spec['title']}", spec["tagline"]), defs(a1, a2, u)]
    s.append(f'<rect width="{W}" height="{H}" rx="22" fill="url(#bg{u})"/>')
    s.append(f'<rect width="{W}" height="{H}" rx="22" fill="url(#grid{u})"/>')
    s.append(f'<circle cx="1110" cy="90" r="260" fill="url(#glow{u})"/>')
    s.append(f'<rect x="0" y="0" width="{W}" height="6" fill="url(#ac{u})"/>')
    # Left column
    s.append(f'<text x="64" y="66" font-size="16" font-weight="700" letter-spacing="2.5" fill="{a1}">PROJECT {spec["id"]} OF 52   ·   {t(short.upper())}</text>')
    y = 66 + 18 + size
    for line in title_lines:
        s.append(f'<text x="62" y="{y}" font-size="{size}" font-weight="700" fill="{INK}">{t(line)}</text>')
        y += size + 8
    y += 4
    for line in tag_lines:
        s.append(f'<text x="64" y="{y}" font-size="22" fill="{MUTED}">{t(line)}</text>')
        y += 31
    s.append(chips(spec["tools"][:6], 64, H - 76, a1, max_right=900))
    # Right panel: big number, then what the folder holds
    px, pw = 950, 270
    s.append(f'<rect x="{px}" y="42" width="{pw}" height="{H - 84}" rx="18" fill="#000000" fill-opacity="0.28" stroke="{LINE}"/>')
    s.append(f'<text x="{px + 22}" y="128" font-size="92" font-weight="800" fill="url(#ac{u})">{spec["id"]}</text>')
    sy = 176
    for label, value in stats:
        s.append(f'<text x="{px + 24}" y="{sy}" font-size="28" font-weight="700" fill="{INK}">{value}</text>'
                 f'<text x="{px + 76}" y="{sy - 2}" font-size="18" fill="{MUTED}">{t(label)}</text>')
        sy += 34
    s.append(f'<text x="{px + 24}" y="{H - 60}" font-size="15" fill="{FAINT}">{total} files, synthetic data only</text>')
    s.append("</svg>\n")
    return "\n".join(s)


def roadmap(spec):
    num = int(spec["id"])
    full, short, a1, a2 = domain_of(num)
    u = f"r{spec['id']}"
    steps = spec["steps"]
    cols = 3
    rows = (len(steps) + cols - 1) // cols
    W, top, cw, ch, gx, gy, left = 1280, 128, 368, 196, 40, 56, 64
    H = top + rows * ch + (rows - 1) * gy + 84
    s = [svg_open(W, H, f"Project {spec['id']} real-world rollout", f"{len(steps)} steps from this repository to production"), defs(a1, a2, u)]
    s.append(f'<rect width="{W}" height="{H}" rx="22" fill="url(#bg{u})"/>')
    s.append(f'<rect width="{W}" height="{H}" rx="22" fill="url(#grid{u})"/>')
    s.append(f'<text x="64" y="62" font-size="16" font-weight="700" letter-spacing="2.5" fill="{a1}">REAL-WORLD ROLLOUT   ·   PROJECT {spec["id"]}</text>')
    s.append(f'<text x="64" y="100" font-size="30" font-weight="700" fill="{INK}">From this repo to production in {len(steps)} steps</text>')
    centres = []
    for i, step in enumerate(steps):
        r, c = divmod(i, cols)
        x = left + c * (cw + gx)
        y = top + r * (ch + gy)
        centres.append((x, y))
    # Connectors under the cards
    for i in range(len(centres) - 1):
        (x1, y1), (x2, y2) = centres[i], centres[i + 1]
        if y1 == y2:
            s.append(f'<path d="M{x1 + cw + 4} {y1 + 44} H{x2 - 8}" stroke="url(#ac{u})" stroke-width="3" fill="none"/>'
                     f'<path d="M{x2 - 16} {y1 + 37} L{x2 - 8} {y1 + 44} L{x2 - 16} {y1 + 51}" stroke="{a2}" stroke-width="3" fill="none"/>')
        else:
            mid = y1 + ch + gy / 2
            s.append(f'<path d="M{x1 + cw / 2} {y1 + ch} V{mid} H{x2 + cw / 2} V{y2}" stroke="url(#ac{u})" stroke-width="3" fill="none" stroke-dasharray="2 7" stroke-linecap="round"/>')
    for i, step in enumerate(steps):
        x, y = centres[i]
        s.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="16" fill="#0d1a31" stroke="{LINE}"/>')
        s.append(f'<rect x="{x}" y="{y}" width="6" height="{ch}" rx="3" fill="url(#ac{u})"/>')
        s.append(f'<circle cx="{x + 46}" cy="{y + 44}" r="22" fill="url(#ac{u})"/>'
                 f'<text x="{x + 46}" y="{y + 52}" font-size="22" font-weight="800" fill="{BG0}" text-anchor="middle">{i + 1}</text>')
        s.append(f'<text x="{x + 82}" y="{y + 38}" font-size="13" font-weight="700" letter-spacing="2" fill="{FAINT}">STEP {i + 1}</text>')
        title_size = 22 if len(step["title"]) <= 20 else 20
        s.append(f'<text x="{x + 82}" y="{y + 62}" font-size="{title_size}" font-weight="700" fill="{INK}">{t(step["title"])}</text>')
        ly = y + 106
        for line in wrap(step["summary"], 32)[:3]:
            s.append(f'<text x="{x + 28}" y="{ly}" font-size="18" fill="{MUTED}">{t(line)}</text>')
            ly += 27
    s.append(f'<text x="64" y="{H - 34}" font-size="16" fill="{FAINT}">Commands, files and a "done when" check for each step are in the section below this image.</text>')
    s.append("</svg>\n")
    return "\n".join(s)


def read_status():
    status = {}
    for line in open(os.path.join(ROOT, "README.md"), encoding="utf-8"):
        m = re.match(r"\| (\d\d) \| (.+?) \| (done|next|todo|later) \|", line)
        if m:
            title = re.sub(r"\[(.+?)\]\(.+?\)", r"\1", m.group(2))
            status[int(m.group(1))] = (title, m.group(3))
    return status


def hero(status):
    done = sum(1 for n in range(1, 60) if status.get(n, ("", ""))[1] == "done")
    a1, a2 = "#38bdf8", "#8b5cf6"
    W, H = 1280, 420
    s = [svg_open(W, H, "Cloud and Security Portfolio", f"{done} of 59 reference builds published"), defs(a1, a2, "h")]
    s.append(f'<rect width="{W}" height="{H}" rx="24" fill="url(#bgh)"/><rect width="{W}" height="{H}" rx="24" fill="url(#gridh)"/>')
    s.append('<circle cx="1060" cy="120" r="320" fill="url(#glowh)"/>')
    s.append(f'<rect x="0" y="0" width="{W}" height="6" fill="url(#ach)"/>')
    s.append(f'<text x="64" y="80" font-size="17" font-weight="700" letter-spacing="3" fill="{a1}">AYUSH PANDEY   ·   CLOUD AND SECURITY TECHNICAL LEAD</text>')
    s.append(f'<text x="62" y="152" font-size="62" font-weight="800" fill="{INK}">Cloud and Security Portfolio</text>')
    for i, line in enumerate(["Reference builds for real problems in Azure, identity, Microsoft 365,",
                              "security operations, networking and AI security, with code you can run."]):
        s.append(f'<text x="64" y="{204 + i * 34}" font-size="24" fill="{MUTED}">{t(line)}</text>')
    s.append(chips([d[1] for d in DOMAINS], 64, 288, a1, size=17, max_right=1220))
    # Progress bar
    bx, by, bw = 64, 360, 760
    s.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="12" rx="6" fill="#ffffff" fill-opacity="0.08"/>')
    s.append(f'<rect x="{bx}" y="{by}" width="{bw * done / 59:.0f}" height="12" rx="6" fill="url(#ach)"/>')
    s.append(f'<text x="{bx + bw + 24}" y="{by + 12}" font-size="20" font-weight="700" fill="{INK}">{done} of 59 published</text>')
    # Decorative shield
    s.append(f'<g transform="translate(1020 60)" opacity="0.9"><path d="M110 0 L210 36 V118 C210 178 166 222 110 242 C54 222 10 178 10 118 V36 Z" fill="none" stroke="url(#ach)" stroke-width="5"/>'
             f'<path d="M110 30 L182 56 V118 C182 160 152 192 110 208 C68 192 38 160 38 118 V56 Z" fill="#ffffff" fill-opacity="0.04" stroke="{LINE}" stroke-width="2"/>'
             f'<path d="M72 120 L100 148 L152 92" fill="none" stroke="{a1}" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/></g>')
    s.append("</svg>\n")
    return "\n".join(s)


def portfolio_map(status):
    W, left, tile_w, tile_h, gap = 1280, 64, 62, 58, 8
    rows = []
    y = 120
    for full, short, a1, a2, rng in DOMAINS + [("Hands-on local builds", "Local", "#38bdf8", "#8b5cf6", range(53, 60))]:
        rows.append((full, a1, a2, list(rng), y))
        y += 34 + tile_h + 40
    H = y + 30
    s = [svg_open(W, H, "Portfolio map", "All 59 projects by domain, with published, in progress and planned status"), defs("#38bdf8", "#8b5cf6", "m")]
    s.append(f'<rect width="{W}" height="{H}" rx="22" fill="url(#bgm)"/><rect width="{W}" height="{H}" rx="22" fill="url(#gridm)"/>')
    s.append(f'<text x="64" y="64" font-size="30" font-weight="700" fill="{INK}">Portfolio map</text>')
    lx = 900
    for label, kind in (("Published", "done"), ("Next", "next"), ("Planned", "todo")):
        fill = {"done": "#38bdf8", "next": "none", "todo": "#ffffff"}[kind]
        op = {"done": "1", "next": "1", "todo": "0.08"}[kind]
        s.append(f'<rect x="{lx}" y="44" width="22" height="22" rx="6" fill="{fill}" fill-opacity="{op}" stroke="#38bdf8" stroke-dasharray="{"4 3" if kind == "next" else "0"}" stroke-opacity="{"1" if kind != "todo" else "0.3"}"/>'
                 f'<text x="{lx + 30}" y="61" font-size="17" fill="{MUTED}">{label}</text>')
        lx += 120
    for full, a1, a2, nums, y in rows:
        done = sum(1 for n in nums if status.get(n, ("", ""))[1] == "done")
        s.append(f'<text x="{left}" y="{y + 18}" font-size="17" font-weight="700" letter-spacing="1.5" fill="{a1}">{t(full.upper())}</text>'
                 f'<text x="{W - 64}" y="{y + 18}" font-size="16" fill="{FAINT}" text-anchor="end">{done} of {len(nums)} published</text>')
        for i, n in enumerate(nums):
            x = left + i * (tile_w + gap)
            ty = y + 34
            st = status.get(n, ("", "todo"))[1]
            if st == "done":
                s.append(f'<rect x="{x}" y="{ty}" width="{tile_w}" height="{tile_h}" rx="10" fill="{a1}"/>'
                         f'<text x="{x + tile_w / 2}" y="{ty + 37}" font-size="22" font-weight="800" fill="{BG0}" text-anchor="middle">{n:02d}</text>')
            elif st == "next":
                s.append(f'<rect x="{x}" y="{ty}" width="{tile_w}" height="{tile_h}" rx="10" fill="#ffffff" fill-opacity="0.05" stroke="{a1}" stroke-width="2.5" stroke-dasharray="6 4"/>'
                         f'<text x="{x + tile_w / 2}" y="{ty + 37}" font-size="22" font-weight="800" fill="{a1}" text-anchor="middle">{n:02d}</text>')
            else:
                s.append(f'<rect x="{x}" y="{ty}" width="{tile_w}" height="{tile_h}" rx="10" fill="#ffffff" fill-opacity="0.05" stroke="#ffffff" stroke-opacity="0.12"/>'
                         f'<text x="{x + tile_w / 2}" y="{ty + 37}" font-size="22" font-weight="700" fill="{FAINT}" text-anchor="middle">{n:02d}</text>')
    s.append("</svg>\n")
    return "\n".join(s)


def how_to_use():
    steps = [
        ("Read At a glance", "Check the scenario and the Look elsewhere row first"),
        ("Run local checks", "Python and shell tools run on sample data, no cloud needed"),
        ("Add your values", "Replace the zero GUIDs, Contoso names and sample files"),
        ("Deploy to a lab", "Use the Deploy commands, then prove it with Verify"),
        ("Go to production", "Work the Checklist, get approval, roll out in stages"),
    ]
    a1, a2 = "#38bdf8", "#8b5cf6"
    W, H, left, cw, gx = 1280, 350, 64, 216, 25
    s = [svg_open(W, H, "How to use a project", "Five steps from reading a project to running it in production"), defs(a1, a2, "u")]
    s.append(f'<rect width="{W}" height="{H}" rx="22" fill="url(#bgu)"/><rect width="{W}" height="{H}" rx="22" fill="url(#gridu)"/>')
    s.append(f'<text x="64" y="66" font-size="30" font-weight="700" fill="{INK}">How to use any project in this repo</text>')
    for i, (title, body) in enumerate(steps):
        x, y = left + i * (cw + gx), 104
        if i:
            s.append(f'<path d="M{x - gx + 2} {y + 40} H{x - 4}" stroke="url(#acu)" stroke-width="3"/><path d="M{x - 12} {y + 33} L{x - 4} {y + 40} L{x - 12} {y + 47}" stroke="{a2}" stroke-width="3" fill="none"/>')
        s.append(f'<rect x="{x}" y="{y}" width="{cw}" height="210" rx="16" fill="#0d1a31" stroke="{LINE}"/>')
        s.append(f'<circle cx="{x + 40}" cy="{y + 40}" r="20" fill="url(#acu)"/><text x="{x + 40}" y="{y + 47}" font-size="20" font-weight="800" fill="{BG0}" text-anchor="middle">{i + 1}</text>')
        s.append(f'<text x="{x + 22}" y="{y + 96}" font-size="19" font-weight="700" fill="{INK}">{t(title)}</text>')
        for j, line in enumerate(wrap(body, 22)[:4]):
            s.append(f'<text x="{x + 22}" y="{y + 126 + j * 24}" font-size="16" fill="{MUTED}">{t(line)}</text>')
    s.append("</svg>\n")
    return "\n".join(s)


def rollout_markdown(spec):
    out = [ROLLOUT_START, "### Real-world rollout, step by step", "",
           f'<p align="center"><img src="images/roadmap.svg" alt="Real-world rollout for project {spec["id"]}: '
           f'{t(", ".join(s["title"] for s in spec["steps"]))}" width="100%"></p>', ""]
    for i, step in enumerate(spec["steps"], 1):
        out += [f"#### Step {i}. {step['title']}", "", step["body"].strip(), ""]
    out.append(ROLLOUT_END)
    return "\n".join(out)


def update_readme(spec):
    path = os.path.join(ROOT, "projects", spec["folder"], "README.md")
    text = open(path, encoding="utf-8").read()
    banner_md = (f'{BANNER_MARK}\n<p align="center"><img src="images/banner.svg" alt="Project {spec["id"]}: '
                 f'{t(spec["title"])}. {t(spec["tagline"])}" width="100%"></p>\n')
    if BANNER_MARK in text:
        text = re.sub(re.escape(BANNER_MARK) + r"\n<p align=\"center\"><img src=\"images/banner.svg\"[^\n]*\n", banner_md, text)
    else:
        text = re.sub(r"\A(# [^\n]+\n)\n", lambda m: m.group(1) + "\n" + banner_md + "\n", text, count=1)
    block = rollout_markdown(spec)
    if ROLLOUT_START in text:
        text = re.sub(re.escape(ROLLOUT_START) + r".*?" + re.escape(ROLLOUT_END), lambda m: block, text, flags=re.S)
    else:
        if "\n## Verify\n" not in text:
            raise SystemExit(f"{path}: no '## Verify' heading to insert before")
        text = text.replace("\n## Verify\n", "\n" + block + "\n\n## Verify\n", 1)
    open(path, "w", encoding="utf-8").write(text)


def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)


def main(argv):
    status = read_status()
    write(os.path.join(ROOT, "docs", "images", "hero.svg"), hero(status))
    write(os.path.join(ROOT, "docs", "images", "portfolio-map.svg"), portfolio_map(status))
    write(os.path.join(ROOT, "docs", "images", "how-to-use.svg"), how_to_use())
    specs = sorted(glob.glob(os.path.join(SPECS, "*.json")))
    for path in specs:
        spec = json.load(open(path, encoding="utf-8"))
        img = os.path.join(ROOT, "projects", spec["folder"], "images")
        write(os.path.join(img, "banner.svg"), banner(spec))
        write(os.path.join(img, "roadmap.svg"), roadmap(spec))
        if "--readmes" in argv:
            update_readme(spec)
    print(f"Built 3 portfolio images and {2 * len(specs)} project images from {len(specs)} specs"
          + (", README sections updated" if "--readmes" in argv else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
