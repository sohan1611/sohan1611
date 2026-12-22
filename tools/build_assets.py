"""Draws the images in assets/ for the profile README.

Everything is laid out as one HTML file, printed to PDF by headless Chrome (one page per image)
and saved as SVGs with the text turned into shapes, because GitHub does not load web fonts.

    pip install pymupdf
    python tools/build_assets.py --fonts <folder>

The fonts folder needs lato-400.woff2, lato-700.woff2, lato-900.woff2, geist-400.ttf and
jetbrains-mono.woff2. When you change words here, change the alt text in README.md too.
"""
import argparse, json, re, subprocess, tempfile
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
ICONS = json.loads((ROOT / "tools/icons.json").read_text())
NAVY = dict(bg="#070C1A", line="#1E2A44", ink="#E3E9FB", muted="#9AA6C0", accent="#ADC6FF")
THEMES = {
    "dark": dict(card="#0B1120", border="#25304A", ink="#E3E9FB", muted="#A3AEC6", accent="#ADC6FF", stroke="#4A5878", chip="#3F3F46", chipink="#FAFAFA", chipmuted="#B8B8BB", live="#7EC4A0", proto="#E3BE5E", dev="#8DB4E2"),
    "light": dict(card="#F7F9FD", border="#D5DCEA", ink="#0F172A", muted="#4C5A75", accent="#3D5FB8", stroke="#9FACC6", chip="#E4E4E7", chipink="#18181B", chipmuted="#5D5D61", live="#2C7D55", proto="#8A6508", dev="#2F66A3"),
}

# name: (text, icon, colour on dark, colour on light). A "label|value" text dims the label.
CHIPS = {
    "location": ("Location|Kolkata", "pin", "#ADC6FF", "#3D5FB8"),
    "internships": ("Open to|Internships", "briefcase", "#7EC4A0", "#2C7D55"),
    "website": ("Website|sohan16.com", "link", "#ADC6FF", "#3D5FB8"),
    "linkedin": ("LinkedIn|sohanm16", "linkedin", "#5AA2F0", "#0A66C2"),
    "email": ("Email|sohanmandal1611", "gmail", "#F0776C", "#D93025"),
    "resume": ("Resume|PDF", "file", "#ADC6FF", "#3D5FB8"),
    "python": ("Python", "python", "#5B9FD6", "#3776AB"),
    "typescript": ("TypeScript", "typescript", "#4A93DD", "#3178C6"),
    "javascript": ("JavaScript", "javascript", "#F0DB4F", "#B79A00"),
    "java": ("Java", "openjdk", "#F0A040", "#C76A00"),
    "c": ("C", "c", "#A8B9CC", "#5C7189"),
    "sql": ("SQL", "database", "#7FB2D9", "#336791"),
    "nextjs": ("Next.js", "nextdotjs", "#FFFFFF", "#000000"),
    "react": ("React", "react", "#61DAFB", "#0E86A8"),
    "fastapi": ("FastAPI", "fastapi", "#2BB8A6", "#009688"),
    "tailwind": ("Tailwind CSS", "tailwindcss", "#38BDF8", "#0891B2"),
    "langgraph": ("LangGraph", "langgraph", "#7CC5B6", "#1C5C55"),
    "langchain": ("LangChain", "langchain", "#7CC5B6", "#1C5C55"),
    "pandas": ("pandas", "pandas", "#A99BF0", "#150458"),
    "scikit-learn": ("scikit-learn", "scikitlearn", "#F7A04B", "#C96A0A"),
    "postgresql": ("PostgreSQL", "postgresql", "#7D9BF0", "#4169E1"),
    "supabase": ("Supabase", "supabase", "#3FCF8E", "#1F9D63"),
    "redis": ("Redis", "redis", "#F0655B", "#DC382D"),
    "prisma": ("Prisma", "prisma", "#9FB0CC", "#2D3748"),
    "duckdb": ("DuckDB", "duckdb", "#FFE94D", "#A68A00"),
    "vercel": ("Vercel", "vercel", "#FFFFFF", "#000000"),
    "cloudflare": ("Cloudflare", "cloudflare", "#F6923E", "#D96A10"),
    "docker": ("Docker", "docker", "#4BA9F2", "#1D7FCB"),
    "github-actions": ("GitHub Actions", "githubactions", "#5BA6FF", "#1F74DB"),
    "pytest": ("Pytest", "pytest", "#3DB8EA", "#0A83B8"),
    "claude-code": ("Claude Code", "claude", "#E08B6D", "#C4603F"),
}
OUTLINE_ICONS = {
    "pin": '<path d="M12 22S20 15 20 9.5A8 8 0 0 0 4 9.5C4 15 12 22 12 22Z"/><circle cx="12" cy="9.5" r="2.8"/>',
    "briefcase": '<rect x="2" y="6" width="20" height="14" rx="2"/><path d="M8 6V4A2 2 0 0 1 10 2H14A2 2 0 0 1 16 4V6M8 6V20M16 6V20"/>',
    "link": '<path d="M10 13A5 5 0 0 0 17.5 13.5L20.5 10.5A5 5 0 0 0 13.5 3.5L11.7 5.2M14 11A5 5 0 0 0 6.5 10.5L3.5 13.5A5 5 0 0 0 10.5 20.5L12.2 18.8"/>',
    "file": '<path d="M15 2H6A2 2 0 0 0 4 4V20A2 2 0 0 0 6 22H18A2 2 0 0 0 20 20V7ZM14 2V6A2 2 0 0 0 16 8H20M8 13H16M8 17H16"/>',
    "database": '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5V19C4 20.7 7.6 22 12 22S20 20.7 20 19V5M4 12C4 13.7 7.6 15 12 15S20 13.7 20 12"/>',
}

PROJECTS = {
    "aspirova": ("Aspirova", "live", "Live", "One searchable home for student opportunities. Daily crawlers index 57,000+ listings from 5,100+ companies and link each one to its original source."),
    "netcoop-ai": ("NetCoop AI", "proto", "24-hour build, IIT Bhubaneswar", "Five specialist agents diagnose campus network faults over a typed JSON protocol and agree on one evidence-backed root cause, or say there isn’t enough evidence."),
    "cogniflow": ("CogniFlow", "proto", "Agentic tutor", "Traces repeated failure to a missing prerequisite with Bayesian Knowledge Tracing, then returns to the goal. 19% fewer attempts to mastery across 80 simulated students."),
    "apex-intel": ("Apex Intel", "dev", "In progress", "Multi-agent due diligence. Market, competitor and risk agents analyse a startup and write a structured investment memo."),
}

# The banner's network, in a 300 x 200 box: node positions with sizes, links, and the routes the lights travel.
NODES = [(150, 98, 7), (46, 40, 5), (140, 18, 4), (248, 34, 5), (284, 112, 4), (226, 170, 5), (120, 184, 4), (30, 134, 5)]
LINKS = [(0, 1), (0, 2), (0, 3), (0, 4), (0, 5), (0, 6), (0, 7), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 1)]
ROUTES = [((1, 0, 5), 0), ((3, 0, 7), 2.4), ((6, 0, 4), 4.8)]
GRAPH_AT = {"hero": (520, 22, 1), "hero-narrow": (276, 14, 0.36)}  # x, y, scale

CODE = [
    "<b>const</b> sohan = {",
    '  <u>studying</u>: <s>"B.Tech CSE @ KIIT"</s>,',
    '  <u>building</u>: [<s>"Aspirova"</s>, <s>"Apex Intel"</s>],',
    '  <u>focus</u>: [<s>"AI systems"</s>, <s>"Data"</s>, <s>"Security"</s>],',
    '  <u>learning</u>: [<s>"DSA"</s>, <s>"GenAI"</s>],',
    "  <u>cgpa</u>: <i>8.75</i>,",
    '  <u>openTo</u>: <s>"Internships"</s>,',
    "};",
    "<b>// sohan16.com</b>",
]


def drawing(slug, c):
    """One small line drawing per project, showing how it works."""
    line = f'fill="none" stroke="{c["stroke"]}" stroke-width="2"'
    hot = f'fill="none" stroke="{c["accent"]}" stroke-width="2.5"'
    dot = lambda x, y, r=6: f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c["card"]}" stroke="{c["stroke"]}" stroke-width="2"/>'
    core = lambda x, y, r=8: f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c["accent"]}"/>'
    if slug == "aspirova":  # many sources, one index
        s = "".join(f'<path d="M4 {y}C60 {y} 70 60 118 60" {line}/>' for y in range(12, 109, 16))
        s += f'<path d="M118 60H146M146 30V90" {hot}/>' + core(118, 60)
        s += "".join(f'<path d="M156 {y}H{x}" {line}/>' for y, x in ((36, 196), (52, 184), (68, 196), (84, 178)))
    elif slug == "netcoop-ai":  # five agents, one cause
        p = [(100, 12), (152, 47), (132, 106), (68, 106), (48, 47)]
        s = "".join(f'<path d="M{a[0]} {a[1]}L{b[0]} {b[1]}" {line}/>' for a, b in zip(p, p[1:] + p[:1]))
        s += "".join(f'<path d="M{x} {y}L100 64" {hot}/>' for x, y in p) + "".join(dot(x, y, 7) for x, y in p) + core(100, 64, 10)
        s = f'<g transform="translate(38 0)">{s}</g>'
    elif slug == "cogniflow":  # a detour to the missing prerequisite, then back to the goal
        s = f'<path d="M12 34H188" {line}/><path d="M100 34C100 70 78 92 56 92C110 104 144 78 144 34H188" {hot}/>'
        s += dot(12, 34) + dot(56, 34) + dot(100, 34) + dot(144, 34) + core(56, 92) + core(188, 34)
    else:  # three analysts, one memo
        s = "".join(f'<path d="M34 {y}H62C84 {y} 84 60 112 60" {line}/><rect x="8" y="{y-10}" width="26" height="20" rx="3" fill="{c["card"]}" stroke="{c["stroke"]}" stroke-width="2"/>' for y in (20, 60, 100))
        s += f'<rect x="112" y="10" width="78" height="100" rx="4" fill="{c["card"]}" stroke="{c["accent"]}" stroke-width="2.5"/><path d="M126 32H158" {hot}/>'
        s += "".join(f'<path d="M126 {y}H{x}" {line}/>' for y, x in ((50, 176), (66, 176), (82, 164)))
    return f'<svg class="drawing" viewBox="0 0 200 120">{s}</svg>'


def network(name):
    x, y, k = GRAPH_AT[name]
    s = "".join(f'<path d="M{NODES[a][0]} {NODES[a][1]}L{NODES[b][0]} {NODES[b][1]}" stroke="{"#4F6596" if a == 0 else "#263555"}" stroke-width="{1.3 / k ** .5}"/>' for a, b in LINKS)
    s += f'<circle cx="150" cy="98" r="30" fill="#0D1629" stroke="#2C3D63"/><circle cx="150" cy="98" r="18" fill="#152240" stroke="#4F6596"/>'
    s += "".join(f'<circle cx="{a}" cy="{b}" r="{r / k ** .3}" fill="{NAVY["accent"] if i == 0 else NAVY["bg"]}" stroke="{NAVY["accent"] if i == 0 else "#7E97CC"}" stroke-width="{1.6 / k ** .5}"/>' for i, (a, b, r) in enumerate(NODES))
    return f'<svg style="position:absolute;left:{x}px;top:{y}px" width="{300 * k}" height="{200 * k}" viewBox="0 0 300 200">{s}</svg>'


def lights(name):
    """Small lights that travel through the banner's network. Hidden when the viewer prefers less motion."""
    x, y, k = GRAPH_AT[name]
    s = ""
    for route, start in ROUTES:
        d = "M" + "L".join(f"{NODES[n][0]} {NODES[n][1]}" for n in route)
        s += f'<circle r="{2.6 / k ** .5:.2f}" fill="#E3E9FB" opacity="0"><animateMotion dur="7.2s" begin="{start}s" repeatCount="indefinite" path="{d}" keyPoints="0;.5;1;1" keyTimes="0;.18;.36;1" calcMode="linear"/><animate attributeName="opacity" dur="7.2s" begin="{start}s" repeatCount="indefinite" values="0;1;1;0;0" keyTimes="0;.04;.32;.36;1"/></circle>'
    return f'<style>@media (prefers-reduced-motion:reduce){{.lights{{display:none}}}}</style><g class="lights" transform="scale(.75) translate({x} {y}) scale({k})">{s}</g>'


def chip(name, theme, c):
    text, ic, *colours = CHIPS[name]
    colour = colours[theme == "light"]
    if ic in OUTLINE_ICONS:
        svg = f'<svg viewBox="0 0 24 24" fill="none" stroke="{colour}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{OUTLINE_ICONS[ic]}</svg>'
    else:
        box = "0 0 512 512" if ic == "linkedin" else "0 0 24 24"
        svg = f'<svg viewBox="{box}" fill="{colour}">' + "".join(f'<path d="{d}"/>' for d in ICONS[ic]) + "</svg>"
    label, _, value = text.rpartition("|")
    return f'<div class="chip {theme}">{svg}{f"<em>{label}</em>" if label else ""}<span>{value}</span></div>'


def images():
    hero = '<p class="path">~/sohan1611</p><h1>Sohan Mandal</h1><p class="tag">Building AI systems, data-driven products{} modern web applications</p><hr><p class="meta">{}</p>'
    yield "hero", f'<div class="hero">{network("hero")}{hero.format("<br>and", "B.Tech CSE, KIIT University<i></i>Kolkata, India<i></i>sohan16.com")}</div>'
    yield "hero-narrow", f'<div class="hero narrow">{network("hero-narrow")}{hero.format(" and", "B.Tech CSE, KIIT University<br>Kolkata, India<i></i>sohan16.com")}</div>'
    yield "about", '<div class="code"><header><i></i><i></i><i></i>sohan.ts</header><ol>' + "".join(f"<li><span>{n}</span><pre>{t}</pre></li>" for n, t in enumerate(CODE, 1)) + "</ol></div>"
    for theme, c in THEMES.items():
        for slug, (title, tone, label, text) in PROJECTS.items():
            yield f"{slug}-{theme}", f'<div class="card {theme}">{drawing(slug, c)}<h2>{title}</h2><p class="label"><i style="background:{c[tone]}"></i>{label}</p><p>{text}</p></div>'
        for name in CHIPS:
            yield f"badges/{name}-{theme}", chip(name, theme, c)


CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:transparent;-webkit-print-color-adjust:exact}
section{width:max-content;break-after:page;overflow:hidden}section:last-of-type{break-after:auto}
.hero{position:relative;width:846px;height:244px;padding:34px 40px;background:%(bg)s;border:1px solid %(line)s;border-radius:12px;color:%(ink)s;font-family:Lato}
.path,.meta{font:14px/20px "JetBrains Mono";color:%(muted)s}
h1{font-weight:900;font-size:54px;line-height:60px;letter-spacing:-1.3px;margin-top:4px}
.tag{font-size:19px;line-height:27px;color:#C5CFE6;margin-top:6px}
hr{width:56px;border:0;border-top:2px solid %(accent)s;margin:15px 0 13px}
.meta{font-size:13px}.meta i{display:inline-block;width:3px;height:3px;border-radius:50%%;background:%(muted)s;margin:0 11px 4px}
.narrow{width:400px;height:284px;padding:26px 24px}.narrow h1{font-size:46px;line-height:52px;margin-top:34px}.narrow .path{font-size:15px}.narrow .tag{font-size:18px;line-height:25px}.narrow hr{margin:15px 0 11px}
.code{width:400px;background:#0B1120;border:1px solid #25304A;border-radius:10px;overflow:hidden;font:12.8px/25px "JetBrains Mono";color:%(ink)s}
.code header{position:relative;height:38px;line-height:37px;text-align:center;font-size:12.5px;color:%(muted)s;background:#111A2E;border-bottom:1px solid #25304A;padding-right:56px}
.code header i{float:left;width:10px;height:10px;border-radius:50%%;background:#34425F;margin:14px 0 0 8px}.code header i:first-child{margin-left:16px}
.code ol{list-style:none;padding:14px 0 16px}.code li{display:flex}.code li span{flex:none;width:32px;text-align:right;color:#5B6A8A;margin-right:14px}
pre{font:inherit}.code b{font-weight:400;color:#8C9ABA}.code u{text-decoration:none;color:#ADC6FF}.code s{text-decoration:none;color:#A9CBA2}.code pre i{font-style:normal;color:#E8BF95}
.card{position:relative;width:406px;height:222px;padding:24px;border-radius:10px;border:1px solid;font-family:Lato}
.card h2{font-weight:900;font-size:25px;line-height:30px;letter-spacing:-.3px}
.card p{font-size:16.5px;line-height:25px;margin-top:16px}.card .label{font-size:15px;line-height:20px;margin-top:5px;white-space:nowrap}
.label i{display:inline-block;width:8px;height:8px;border-radius:50%%;margin-right:8px}
.drawing{position:absolute;right:22px;top:24px;width:95px;height:57px}
.chip{display:flex;align-items:center;height:32px;padding:0 12px;border:1px solid;border-radius:6px;font:14px/30px Geist;white-space:nowrap}
.chip svg{width:16px;height:16px;margin-right:8px}.chip em{font-style:normal;margin-right:7px}
""" % NAVY + "".join(".card.%s{background:%s;border-color:%s;color:%s}.card.%s p{color:%s}.chip.%s{border-color:%s;color:%s}.chip.%s em{color:%s}" % (t, c["card"], c["border"], c["ink"], t, c["muted"], t, c["chip"], c["chipink"], t, c["chipmuted"]) for t, c in THEMES.items())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fonts", type=Path, required=True)
    ap.add_argument("--chrome", default=r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    a = ap.parse_args()
    items = list(images())
    face = lambda family, weight, file: f'@font-face{{font-family:"{family}";font-weight:{weight};src:url("{(a.fonts.resolve() / file).as_uri()}")}}'
    faces = "".join(face("Lato", w, f"lato-{w}.woff2") for w in (400, 700, 900)) + face("Geist", 400, "geist-400.ttf") + face("JetBrains Mono", "100 800", "jetbrains-mono.woff2")
    page = f"""<!doctype html><meta charset="utf-8"><style>{faces}{CSS}</style>{"".join(f"<section>{h}</section>" for _, h in items)}<script>
document.fonts.ready.then(()=>{{let css="";document.querySelectorAll("section").forEach((s,i)=>{{const r=s.getBoundingClientRect(),w=Math.ceil(r.width),h=Math.ceil(r.height);
if(s.firstChild.className.startsWith("chip"))s.firstChild.style.width=w+"px";s.style.height=h+"px";s.style.page="p"+i;css+=`@page p${{i}}{{margin:0;size:${{w}}px ${{h}}px}}`}});
const e=document.createElement("style");e.textContent=css;document.head.append(e)}});</script>"""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        html, pdf = Path(tmp, "page.html"), Path(tmp, "page.pdf")
        html.write_text(page, encoding="utf-8")
        subprocess.run([a.chrome, "--headless", "--disable-gpu", f"--user-data-dir={tmp}/profile", "--no-pdf-header-footer", "--virtual-time-budget=5000", f"--print-to-pdf={pdf}", html.as_uri()], check=True, capture_output=True, timeout=60)
        with pymupdf.open(pdf) as doc:
            assert len(doc) == len(items), f"{len(items)} images but {len(doc)} pages"
            (ROOT / "assets/badges").mkdir(parents=True, exist_ok=True)
            for (name, _), sheet in zip(items, doc):
                w, h = round(sheet.rect.width / 0.75), round(sheet.rect.height / 0.75)
                svg = sheet.get_svg_image(text_as_path=True)
                svg = re.sub(r"<svg ([^>]*?)>", lambda m: "<svg " + re.sub(r'\b(width|height)="[^"]*"', lambda b: f'{b[1]}="{w if b[1] == "width" else h}"', m[1]) + ">", svg, count=1)
                svg = re.sub(r"(\.\d{4})\d+", r"\1", re.sub(r' data-text="[^"]*"', "", svg))
                if name in GRAPH_AT:
                    svg = svg.replace("</svg>", lights(name) + "</svg>")
                (ROOT / f"assets/{name}.svg").write_text(svg, encoding="utf-8", newline="\n")
                print(f"{name} {w}x{h} {len(svg) // 1024}KB")


if __name__ == "__main__":
    main()
