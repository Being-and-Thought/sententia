"""Build the Sententia site into web/_site: python3 -m web.build

The home page is web/index.html. The writing pages are made from the repo's own Markdown, so each piece is
written once and the site never drifts from it.
"""
import re
import shutil
from html import escape
from pathlib import Path

from sententia.report import CSS, FONTS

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

SITE_CSS = """
body { padding-top:24px; }
nav { max-width:820px; margin:0 auto 40px; display:flex; flex-wrap:wrap; gap:8px 20px; align-items:center; }
nav .home { font-family:Fraunces,Georgia,serif; font-size:20px; margin-right:auto; }
nav a { color:var(--ink); text-decoration:none; } nav a:hover { text-decoration:underline; }
a { color:var(--teal); }
.prose { background:var(--card); border:2px solid var(--line); border-radius:40px; padding:40px 28px;
  overflow-wrap:anywhere; }
@media (max-width:520px) { .prose, .hero { padding:28px 18px; border-radius:28px; } }
.prose h1 { margin-top:0; } .prose h2 { margin:40px 0 12px; }
.prose p, .prose li { max-width:68ch; }
.prose img { max-width:100%; height:auto; border-radius:16px; }
pre { background:var(--bg); border:2px solid var(--line); border-radius:16px; padding:16px; overflow-x:auto; }
pre code, .prose code { white-space:pre; font-size:13px; }
.prose p code, .prose li code, .prose td code { white-space:normal; background:var(--bg);
  padding:1px 5px; border-radius:6px; }
.cards { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr)); gap:12px; margin-top:20px; }
.card { background:var(--bg); border:2px solid var(--line); border-radius:24px; padding:20px; color:inherit;
  text-decoration:none; display:block; }
.cards.three { grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr)); }
a.card:hover { box-shadow:4px 4px 0 0 var(--shadow); }
.card h3 { font-family:Fraunces,Georgia,serif; font-weight:400; font-size:22px; margin:4px 0 6px; }
.card p { margin:0; color:var(--ink-2); font-size:15px; }
.hero { background:var(--hero); color:var(--hero-ink); border:2px solid var(--shadow);
  box-shadow:6px 6px 0 0 var(--shadow); border-radius:40px; padding:32px 28px; margin-top:32px; }
.hero pre { background:transparent; border-color:currentColor; color:inherit; margin:16px 0 0; }
.hero p { margin:0; opacity:.85; }
.steps { counter-reset:step; list-style:none; padding:0; }
.steps li { counter-increment:step; position:relative; padding-left:44px; margin:0 0 20px; }
.steps li::before { content:counter(step); position:absolute; left:0; top:0; width:30px; height:30px; border-radius:50%;
  background:var(--lilac-bg); color:var(--lilac); display:grid; place-items:center; font-weight:600; font-size:14px; }
footer { max-width:820px; margin:48px auto 0; color:var(--ink-2); font-size:14px; }
"""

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
            html.append(f"<h{level}>{inline(line[level:].strip())}</h{level}>")
            kind = None
        elif new == "html":  # raw HTML in the repo's own Markdown, such as the screenshots, passes through
            html.append(line.strip())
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


def page(title: str, body: str, description: str) -> str:
    nav = "".join(f'<a href="{p}">{label}</a>' for p, label in PAGES.values())
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(description)}">
<link rel="stylesheet" href="{FONTS}"><style>{CSS}{SITE_CSS}</style></head>
<body><nav><a class="home" href="index.html">Sententia</a>{nav}<a href="{REPO}">Source</a></nav>
<main>{body}</main>
<footer>Sententia is open source under the Apache License 2.0.</footer></body></html>
"""


def build() -> Path:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    home = (ROOT / "web" / "index.html").read_text()
    (OUT / "index.html").write_text(page("Sententia", home, "Write down your own view before an AI answers."))
    for src, (name, label) in PAGES.items():
        text = (ROOT / src).read_text()
        title = text.splitlines()[0].lstrip("# ").strip()
        (OUT / name).write_text(page(f"{label} · Sententia", f'<article class="prose">{markdown(text)}</article>',
                                     title))
    return OUT


if __name__ == "__main__":
    print(build() / "index.html")
