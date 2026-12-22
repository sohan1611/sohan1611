"""Draws the images in assets/ for the profile README.

Each image is laid out as HTML, printed to PDF by headless Chrome and saved as an SVG with the
text turned into shapes, because GitHub does not load web fonts. Every image comes in four
versions: wide and narrow (phones and tablets), each for dark and light mode.

    pip install pymupdf
    python tools/build_assets.py --fonts <folder with lato-400, lato-700 and lato-900 .woff2>

When you change words here, change the matching alt text in README.md too.
"""
import argparse, json, re, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
ICONS = json.loads((ROOT / "tools/icons.json").read_text())
THEMES = {
    "dark": dict(ink="#EDF0F2", muted="#AAB1B8", rule="#323A43", panel="#121518", copper="#D2A38B", mark="#A96A49", line="#59636E", live="#7EC4A0", proto="#E3BE5E", dev="#8DB4E2"),
    "light": dict(ink="#1B2025", muted="#56606A", rule="#D3D8DD", panel="#F5F6F7", copper="#8F5537", mark="#A96A49", line="#9AA3AC", live="#2C7D55", proto="#8A6508", dev="#2F66A3"),
}
WIDTH = {"wide": 846, "narrow": 400}

FACTS = [("Studying", "B.Tech CSE, KIIT University"), ("Graduating", "2028, CGPA 8.75"), ("Based in", "Kolkata, India"), ("Open to", "Internships")]

PROJECTS = {
    "aspirova": ("Aspirova", "live", "Live",
        "One searchable home for student opportunities. Daily crawlers index 57,000+ listings from 5,100+ companies, and every one links back to its original source."),
    "netcoop-ai": ("NetCoop AI", "proto", "24-hour build, IIT Bhubaneswar",
        "Five specialist agents diagnose campus network faults over a typed JSON protocol and agree on one evidence-backed root cause, or say there isn’t enough evidence."),
    "cogniflow": ("CogniFlow", "proto", "Agentic tutor",
        "Traces repeated failure to a missing prerequisite with Bayesian Knowledge Tracing, teaches it, then returns to the goal. 19% fewer attempts to mastery across 80 simulated students."),
    "apex-intel": ("Apex Intel", "dev", "In progress",
        "Multi-agent due diligence. Market, competitor and risk agents analyse a startup and write a structured investment memo."),
}

STACK = [
    ("Languages", [("Python", "python"), ("TypeScript", "typescript"), ("JavaScript", "javascript"), ("Java", "openjdk"), ("C", "c"), ("SQL", "sql")]),
    ("Frameworks and AI", [("Next.js", "nextdotjs"), ("React", "react"), ("FastAPI", "fastapi"), ("Tailwind CSS", "tailwindcss"), ("LangGraph", "langgraph"), ("LangChain", "langchain"), ("pandas", "pandas"), ("scikit-learn", "scikitlearn")]),
    ("Data", [("PostgreSQL", "postgresql"), ("Supabase", "supabase"), ("Redis", "redis"), ("Prisma", "prisma"), ("DuckDB", "duckdb")]),
    ("Cloud and tooling", [("Vercel", "vercel"), ("Cloudflare", "cloudflare"), ("Docker", "docker"), ("GitHub Actions", "githubactions"), ("Pytest", "pytest"), ("Claude Code", "claude")]),
]


def drawing(slug, c):
    """One small line drawing per project, showing how it works."""
    line = f'fill="none" stroke="{c["line"]}" stroke-width="1.5"'
    hot = f'fill="none" stroke="{c["copper"]}" stroke-width="2"'
    dot = lambda x, y, r=5: f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c["bg"]}" stroke="{c["line"]}" stroke-width="1.5"/>'
    core = lambda x, y, r=7: f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c["copper"]}"/>'
    if slug == "aspirova":  # many sources, one index
        s = "".join(f'<path d="M4 {y}C60 {y} 70 60 118 60" {line}/>' for y in range(8, 113, 13))
        s += f'<path d="M118 60H146" {hot}/>' + core(118, 60)
        s += f'<path d="M146 30V90" {hot}/>' + "".join(f'<path d="M156 {y}H{x}" {line}/>' for y, x in ((34, 196), (47, 184), (60, 196), (73, 178), (86, 190)))
    elif slug == "netcoop-ai":  # five agents, one cause
        p = [(100, 12), (152, 47), (132, 106), (68, 106), (48, 47)]
        s = "".join(f'<path d="M{a[0]} {a[1]}L{b[0]} {b[1]}" {line}/>' for a, b in zip(p, p[1:] + p[:1]))
        s += "".join(f'<path d="M{x} {y}L100 64" {hot}/>' for x, y in p) + "".join(dot(x, y, 6) for x, y in p) + core(100, 64, 9)
    elif slug == "cogniflow":  # a detour to the missing prerequisite, then back to the goal
        s = f'<path d="M12 34H188" {line}/><path d="M100 34C100 70 78 92 56 92" {hot}/><path d="M56 92C110 104 144 78 144 34" {hot}/><path d="M144 34H188" {hot}/>'
        s += dot(12, 34) + dot(56, 34) + dot(100, 34) + dot(144, 34) + core(56, 92) + core(188, 34)
    else:  # three analysts, one memo
        s = "".join(f'<path d="M34 {y}H62C84 {y} 84 60 112 60" {line}/><rect x="8" y="{y-10}" width="26" height="20" rx="2" fill="{c["bg"]}" stroke="{c["line"]}" stroke-width="1.5"/>' for y in (20, 60, 100))
        s += f'<rect x="112" y="12" width="74" height="96" rx="3" fill="{c["bg"]}" stroke="{c["copper"]}" stroke-width="2"/><path d="M126 32H158" {hot}/>'
        s += "".join(f'<path d="M126 {y}H{x}" {line}/>' for y, x in ((48, 172), (60, 172), (72, 166), (92, 150)))
    return f'<svg class="drawing" viewBox="0 0 200 120">{s}</svg>'


def icon(name, c):
    if name == "sql":  # no brand mark, so a plain database cylinder
        return f'<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="{c["muted"]}" stroke-width="2"><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5V19C4 20.7 7.6 22 12 22S20 20.7 20 19V5M4 12C4 13.7 7.6 15 12 15S20 13.7 20 12"/></svg>'
    return f'<svg class="icon" viewBox="0 0 24 24" fill="{c["muted"]}">' + "".join(f'<path d="{d}"/>' for d in ICONS[name]) + "</svg>"


def body(name, c):
    if name == "hero":
        facts = "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in FACTS)
        return f'<section class="hero"><h1>Sohan Mandal</h1><p>Building AI systems, data-driven products and modern web applications.</p><dl>{facts}</dl></section>'
    if name == "stack":
        rows = "".join(f'<div class="row"><h3>{g}</h3><ul>' + "".join(f"<li>{icon(i, c)}{n}</li>" for n, i in items) + "</ul></div>" for g, items in STACK)
        return f'<section class="stack">{rows}</section>'
    title, tone, label, text = PROJECTS[name]
    return f'<section class="project"><div><h2>{title}</h2><span class="label"><i style="background:{c[tone]}"></i>{label}</span><p>{text}</p></div>{drawing(name, c)}</section>'


CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:%(w)spx;background:transparent;-webkit-print-color-adjust:exact}
body{font-family:Lato;color:%(ink)s;overflow:hidden}
.hero{background:%(panel)s;border:1px solid %(rule)s;border-radius:8px;padding:56px 44px 32px}
h1{font-weight:900;font-size:68px;line-height:1;letter-spacing:-1.8px}
.hero p{font-size:23px;line-height:1.4;color:%(muted)s;margin-top:18px}
dl{display:flex;justify-content:space-between;border-top:1px solid %(rule)s;margin-top:48px;padding-top:22px}
dt{font-size:15px;color:%(copper)s;margin-bottom:6px}
dd{font-size:17px;font-weight:700}
.project{display:flex;justify-content:space-between;align-items:center;gap:48px;border-top:1px solid %(rule)s;padding:28px 0 14px}
.project>div{flex:1}
h2{display:inline-block;font-weight:900;font-size:30px;line-height:1.1;letter-spacing:-.4px;margin-right:16px}
.label{font-size:16px;color:%(muted)s;white-space:nowrap}
.label i{display:inline-block;width:9px;height:9px;border-radius:50%%;margin-right:8px}
.project p{font-size:18px;line-height:1.5;color:%(muted)s;margin-top:12px}
.drawing{width:200px;height:120px;flex:none}
.row{display:flex;border-top:1px solid %(rule)s;padding:20px 0 6px}
h3{width:196px;flex:none;font-size:17px;line-height:24px;font-weight:700}
ul{display:flex;flex-wrap:wrap;list-style:none}
li{display:flex;align-items:center;font-size:17px;line-height:24px;color:%(ink)s;margin:0 28px 14px 0;white-space:nowrap}
.icon{width:18px;height:18px;margin-right:9px;flex:none}
"""
NARROW = """
.hero{padding:34px 24px 24px}
h1{font-size:50px;letter-spacing:-1.3px}
.hero p{font-size:19px;margin-top:14px}
dl{display:block;margin-top:28px;padding-top:16px}
dl div{display:flex;padding:5px 0}
dt{width:96px;margin:0;font-size:16px;line-height:22px}
dd{font-size:16px;line-height:22px}
.project{display:block;position:relative;padding-top:24px}
h2{display:block;font-size:28px;margin:0 0 8px}
.project p{font-size:17px;margin-top:18px}
.drawing{position:absolute;right:0;top:20px;width:105px;height:63px}
.row{display:block;padding:16px 0 4px}
h3{margin-bottom:12px}
li{margin:0 22px 13px 0}
"""


def build(job):
    name, size, theme, fonts, chrome = job
    c = dict(THEMES[theme], w=WIDTH[size])
    c["bg"] = "#0D1117" if theme == "dark" else "#FFFFFF"  # GitHub's page colours
    faces = "".join(f'@font-face{{font-family:Lato;font-weight:{w};src:url("{(fonts / f"lato-{w}.woff2").as_uri()}")}}' for w in (400, 700, 900))
    page = f"""<!doctype html><meta charset="utf-8"><style>{faces}{CSS % c}{NARROW if size == "narrow" else ""}</style><body>{body(name, c)}<script>
const s=document.createElement("style");document.head.append(s);
document.fonts.ready.then(()=>{{s.textContent=`@page{{margin:0;size:{WIDTH[size]}px ${{Math.ceil(document.querySelector("section").getBoundingClientRect().height)+1}}px}}`}});
</script>"""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        html, pdf = Path(tmp, "page.html"), Path(tmp, "page.pdf")
        html.write_text(page, encoding="utf-8")
        subprocess.run([chrome, "--headless", "--disable-gpu", f"--user-data-dir={tmp}/profile", "--no-pdf-header-footer", "--virtual-time-budget=3000", f"--print-to-pdf={pdf}", html.as_uri()], check=True, capture_output=True, timeout=50)
        with pymupdf.open(pdf) as doc:
            assert len(doc) == 1, f"{name} {size} spilled onto {len(doc)} pages"
            fonts_used = {f[3] for f in doc[0].get_fonts()}
            assert all("Lato" in f for f in fonts_used), fonts_used
            rect, svg = doc[0].rect, doc[0].get_svg_image(text_as_path=True)
    w, h = round(rect.width / 0.75), round(rect.height / 0.75)
    svg = re.sub(r"<svg ([^>]*?)>", lambda m: "<svg " + re.sub(r'\b(width|height)="[^"]*"', lambda a: f'{a[1]}="{w if a[1] == "width" else h}"', m[1]) + ">", svg, count=1)
    svg = re.sub(r' data-text="[^"]*"', "", svg)
    svg = re.sub(r"(\.\d{4})\d+", r"\1", svg)
    out = ROOT / f"assets/{name}-{size}-{theme}.svg"
    out.write_text(svg, encoding="utf-8", newline="\n")
    return f"{out.name} {w}x{h} {out.stat().st_size // 1024}KB"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--fonts", type=Path, required=True)
    ap.add_argument("--chrome", default=r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    a = ap.parse_args()
    jobs = [(n, s, t, a.fonts.resolve(), a.chrome) for n in ("hero", *PROJECTS, "stack") for s in WIDTH for t in THEMES]
    with ThreadPoolExecutor(4) as pool:
        for line in pool.map(build, jobs):
            print(line)
