"""Build the Sententia site into web/_site: python3 -m web.build

The home page is web/index.html. The writing pages are made from the repo's own Markdown, so each piece is
written once and the site never drifts from it.
"""
import re
import shutil
from html import escape
from pathlib import Path

from sententia.report import CSS as REPORT_CSS

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "web" / "_site"
REPO = "https://github.com/Joe-Speed/sententia"
PAGES = {  # Markdown source -> page, and the short label used in the nav
    "README.md": ("guide.html", "Guide"),
    "RESEARCH.md": ("research.html", "Research"),
    "DIRECTION.md": ("direction.html", "Direction"),
    "PRIVACY.md": ("privacy.html", "Privacy"),
}
LINKS = {src: page for src, (page, _) in PAGES.items()} | {"LICENSE": f"{REPO}/blob/main/LICENSE",
                                                          "SECURITY.md": f"{REPO}/blob/main/SECURITY.md",
                                                          "CONTRIBUTING.md": f"{REPO}/blob/main/CONTRIBUTING.md",
                                                          "CODE_OF_CONDUCT.md": f"{REPO}/blob/main/CODE_OF_CONDUCT.md"}

# The site shares the personal report's look (sententia/report.py) and adds its own layer from web/site.css.
SITE_CSS = REPORT_CSS + (Path(__file__).parent / "site.css").read_text()
FACES = [  # (family, file stem, weight, style); each stem has a -latin and a -latin-ext file in web/fonts
    ("Fraunces", "fraunces", "400 500", "normal"), ("Fraunces", "fraunces-italic", "400 500", "italic"),
    ("Manrope", "manrope", "400 700", "normal"), ("JetBrains Mono", "jetbrains-mono-400", "400", "normal"),
]
LATIN = "U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+2000-206F, U+20AC, U+2122, U+2212"
LATIN_EXT = "U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+1E00-1EFF, U+2C60-2C7F, U+A720-A7FF"
FONT_CSS = "".join(
    f'@font-face{{font-family:"{fam}";src:url("fonts/{stem}-{sub}.woff2") format("woff2");font-weight:{w};'
    f"font-style:{style};font-display:swap;unicode-range:{rng}}}"
    for fam, stem, w, style in FACES for sub, rng in (("latin", LATIN), ("latin-ext", LATIN_EXT)))

INLINE = [
    (re.compile(r"\*\*([^*]+)\*\*"), r"<strong>\1</strong>"),
    (re.compile(r"(?<![*\w])\*([^*\s][^*]*)\*(?![*\w])"), r"<em>\1</em>"),
]
LINK = re.compile(r"\[([^\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)")  # allows one level of brackets, as in DOIs
BARE_URL = re.compile(r"(?<![(\[])https://(?:[^\s<()]|\([^\s<()]*\))+")


def inline(text: str) -> str:
    """Escape a line of Markdown and apply code, bold, italic and links. Code spans are left untouched."""
    parts = re.split(r"(`[^`]+`)", text)
    out = []
    for part in parts:
        if part.startswith("`") and part.endswith("`") and len(part) > 1:
            out.append(f"<code>{escape(part[1:-1])}</code>")
            continue
        s = escape(part, quote=False)
        for pattern, repl in INLINE:
            s = pattern.sub(repl, s)
        s = BARE_URL.sub(lambda m: f'<a href="{m[0]}">{m[0]}</a>', s)
        out.append(LINK.sub(lambda m: f'<a href="{escape(LINKS.get(m[2], m[2]))}">{m[1]}</a>', s))
    return "".join(out)


SHOTS_URL = "https://raw.githubusercontent.com/Joe-Speed/sententia/main/docs/screenshots/"


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"[`*]", "", text).lower()).strip("-")


def contents(html: str) -> str:
    """A list of the page's sections, placed after the opening paragraph, for pages long enough to need one."""
    heads = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', html)
    if len(heads) < 5:
        return html
    items = "".join(f'<li><a href="#{i}">{label}</a></li>' for i, label in heads)
    nav = f'<nav class="on-page" aria-label="On this page"><ol>{items}</ol></nav>'
    at = html.find("<h2")  # after the whole opening, before the first section
    return html[:at] + nav + html[at:]


def markdown(text: str) -> str:
    """The subset of Markdown the repo's documents use: headings, paragraphs, lists, tables and fenced code."""
    html, block, kind = [], [], None

    def flush():
        if kind == "p":
            html.append(f"<p>{inline(' '.join(block))}</p>")
        elif kind == "ul":
            html.append("<ul>" + "".join(f"<li>{inline(i)}</li>" for i in block) + "</ul>")
        elif kind == "table":
            html.append(_table(block))
        elif kind == "code":
            html.append(f"<pre><code>{escape(chr(10).join(block))}</code></pre>")
        block.clear()

    for line in text.splitlines():
        if kind == "code":
            if line.startswith("```"):
                flush()
                kind = None
            else:
                block.append(line)
            continue
        new = ("code" if line.startswith("```") else "h" if line.startswith("#")
               else "html" if line.lstrip().startswith("<") else "table" if line.startswith("|")
               else "ul" if line.startswith("- ") else None if not line.strip() else "p")
        if new != kind or new in ("h", "code", "html"):
            flush()
            kind = new
        if new == "h":
            level = len(line) - len(line.lstrip("#"))
            text = line[level:].strip()
            anchor = f' id="{slug(text)}"' if level == 2 else ""
            html.append(f"<h{level}{anchor}>{inline(text)}</h{level}>")
            kind = None
        elif new == "html":  # raw HTML in the repo's own Markdown, such as the screenshots, passes through
            html.append(line.strip().replace(SHOTS_URL, "screenshots/"))
            kind = None
        elif new in ("p", "table"):
            block.append(line)
        elif new == "ul":
            block.append(line[2:])
    flush()
    return "\n".join(html)


def _table(rows: list[str]) -> str:
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    body = [r for r in cells[1:] if not all(set(c) <= set("-: ") for c in r)]
    head = "".join(f"<th>{inline(c)}</th>" for c in cells[0])
    rows_html = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body)
    return f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{rows_html}</tbody></table></div>'


CHEVRON = ('<svg viewBox="0 0 16 16" aria-hidden="true"><path{flip} d="M5 2.5 10.5 8 5 13.5" fill="none" '
           'stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def turn(current: str) -> str:
    """Previous and next pages, in the order of the running head, at the foot of each page."""
    order = [("index.html", "Home")] + list(PAGES.values())
    i = [p for p, _ in order].index(current)
    back = CHEVRON.format(flip=' transform="rotate(180 8 8)"')
    prev = f'<a rel="prev" href="{order[i - 1][0]}">{back}{order[i - 1][1]}</a>' if i else "<span></span>"
    on = CHEVRON.format(flip="")
    nxt = f'<a rel="next" href="{order[i + 1][0]}">{order[i + 1][1]}{on}</a>' if i + 1 < len(order) else ""
    return f'<nav class="turn" aria-label="Previous and next">{prev}{nxt}</nav>'


def page(title: str, body: str, description: str, current: str = "index.html") -> str:
    mark = ' aria-current="page"'
    nav = "".join(f'<a href="{p}"{mark if p == current else ""}>{label}</a>' for p, label in PAGES.values())
    home = mark if current == "index.html" else ""
    return f"""<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(description)}">
<link rel="preload" href="fonts/manrope-latin.woff2" as="font" type="font/woff2" crossorigin>
<style>{FONT_CSS}{SITE_CSS}</style></head>
<body><div class="book">
<header class="running-head"><a class="name" href="index.html"{home}>Sententia</a>
<nav aria-label="Pages">{nav}<a href="{REPO}">Source</a></nav></header>
<main>{body}{turn(current)}</main>
<footer class="colophon"><p>Sententia is open source under the Apache License 2.0.
<a href="{REPO}">The source is on GitHub.</a></p></footer>
</div></body></html>
"""


def build() -> Path:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    home = (ROOT / "web" / "index.html").read_text()
    shutil.copytree(ROOT / "web" / "fonts", OUT / "fonts")
    shutil.copytree(ROOT / "docs" / "screenshots", OUT / "screenshots",
                    ignore=shutil.ignore_patterns("*.py", "__pycache__"))
    (OUT / "index.html").write_text(page("Sententia", home, "Write down your own view before an AI answers."))
    for src, (name, label) in PAGES.items():
        text = (ROOT / src).read_text()
        title = text.splitlines()[0].lstrip("# ").strip()
        body = f'<article class="prose">{contents(markdown(text))}</article>'
        (OUT / name).write_text(page(f"{label} · Sententia", body, title, name))
    return OUT


if __name__ == "__main__":
    print(build() / "index.html")
