"""Build the Sententia site into web/_site: python3 -m web.build

The home page is web/index.html. The writing pages are made from the repo's own Markdown, so each piece is
written once and the site never drifts from it.
"""
import re
import shutil
from html import escape
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "web" / "_site"
REPO = "https://github.com/Being-and-Thought/sententia"
TAGLINE = "Write down what you think before the AI answers, so you can see whether it changes your mind."
PAGES = {  # Markdown source -> the page's address (a folder, so it has no .html), and its label in the nav
    "README.md": ("guide", "Guide"),
    "RESEARCH.md": ("research", "Research"),
    "DIRECTION.md": ("direction", "Direction"),
    "PRIVACY.md": ("privacy", "Privacy"),
}
# Every Markdown page sits one folder down, so its links to other pages go up one level first.
LINKS = {src: f"../{slug}/" for src, (slug, _) in PAGES.items()} | {"LICENSE": f"{REPO}/blob/main/LICENSE",
                                                          "SECURITY.md": f"{REPO}/blob/main/SECURITY.md",
                                                          "CONTRIBUTING.md": f"{REPO}/blob/main/CONTRIBUTING.md",
                                                          "CODE_OF_CONDUCT.md": f"{REPO}/blob/main/CODE_OF_CONDUCT.md"}
# The README links to pages by their full GitHub address, so the links also work on PyPI; on the site they stay local.
LINKS |= {f"{REPO}/blob/main/{src}": f"../{slug}/" for src, (slug, _) in PAGES.items()}

SITE_CSS = (Path(__file__).parent / "site.css").read_text()  # styled like beingandthought.com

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


ORDERED = re.compile(r"\d+\. ")  # a numbered list item
SHOTS_URL = "https://raw.githubusercontent.com/Being-and-Thought/sententia/main/docs/screenshots/"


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
        elif kind in ("ul", "ol"):
            html.append(f"<{kind}>" + "".join(f"<li>{inline(i)}</li>" for i in block) + f"</{kind}>")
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
               else "ul" if line.startswith("- ") else "ol" if ORDERED.match(line)
               else None if not line.strip() else "p")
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
            html.append(line.strip().replace(SHOTS_URL, "../screenshots/"))
            kind = None
        elif new in ("p", "table"):
            block.append(line)
        elif new == "ul":
            block.append(line[2:])
        elif new == "ol":
            block.append(ORDERED.sub("", line, count=1))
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


def href(slug: str, current: str) -> str:
    """The relative link from the current page to slug; the home page is the empty slug."""
    return ("../" if current else "") + (f"{slug}/" if slug else "") or "./"


def turn(current: str) -> str:
    """Previous and next pages, in the order of the running head, at the foot of each page."""
    order = [("", "Home")] + list(PAGES.values())
    i = [p for p, _ in order].index(current)
    back = CHEVRON.format(flip=' transform="rotate(180 8 8)"')
    prev = (f'<a rel="prev" href="{href(order[i - 1][0], current)}">{back}{order[i - 1][1]}</a>' if i
            else "<span></span>")
    on = CHEVRON.format(flip="")
    nxt = (f'<a rel="next" href="{href(order[i + 1][0], current)}">{order[i + 1][1]}{on}</a>'
           if i + 1 < len(order) else "")
    return f'<nav class="turn" aria-label="Previous and next">{prev}{nxt}</nav>'


def page(title: str, body: str, description: str, current: str = "") -> str:
    mark = ' aria-current="page"'
    nav = "".join(f'<a href="{href(p, current)}"{mark if p == current else ""}>{label}</a>'
                  for p, label in PAGES.values())
    home = mark if not current else ""
    return f"""<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(description)}">
<link rel="icon" href="{href("", current)}icon.png">
<link rel="apple-touch-icon" href="{href("", current)}apple-touch-icon.png">
<style>{SITE_CSS}</style></head>
<body><div class="book">
<header class="running-head"><a class="name" href="{href("", current)}"{home}>Sententia</a>
<nav aria-label="Pages">{nav}<a href="{REPO}">Source</a></nav></header>
<main>{body}{turn(current)}</main>
<footer class="colophon"><p>A <a href="https://www.beingandthought.com/">Being and Thought</a> project.
Open source under the Apache License 2.0. <a href="{REPO}">Source on GitHub</a>.</p></footer>
</div></body></html>
"""


def build() -> Path:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    home = (ROOT / "web" / "index.html").read_text()
    shutil.copy(ROOT / "extension" / "icons" / "icon-32.png", OUT / "icon.png")  # the same S as the extension
    shutil.copy(ROOT / "docs" / "logo" / "apple-touch-icon.png", OUT / "apple-touch-icon.png")
    shutil.copytree(ROOT / "docs" / "screenshots", OUT / "screenshots",
                    ignore=shutil.ignore_patterns("*.py", "__pycache__"))
    (OUT / "index.html").write_text(page("Sententia", home, TAGLINE))
    for src, (name, label) in PAGES.items():
        text = (ROOT / src).read_text()
        title = text.splitlines()[0].lstrip("# ").strip()
        if src == "README.md":  # its title only repeats the name in the running head, and badges are for GitHub
            text = "\n".join(line for line in text.split("\n")[1:] if not line.startswith("[!["))
        body = f'<article class="prose">{contents(markdown(text))}</article>'
        (OUT / name).mkdir()
        (OUT / name / "index.html").write_text(page(f"{label} · Sententia", body, title, name))
        # The old address, page.html, still works by forwarding to the new one.
        (OUT / f"{name}.html").write_text(
            f'<!doctype html><meta charset="utf-8"><title>{escape(label)} · Sententia</title>'
            f'<link rel="canonical" href="{name}/"><meta http-equiv="refresh" content="0; url={name}/">'
            f'<p><a href="{name}/">{escape(label)}</a></p>')
    return OUT


if __name__ == "__main__":
    print(build() / "index.html")
