"""Static HTML report of your record: sen report. Stdlib only, no JS."""
import time
from collections import defaultdict
from datetime import datetime
from html import escape
from pathlib import Path

from . import ledger, store, team
from .prompts import EMPTY

W, H, PAD, LEFT = 640, 220, 36, 52  # chart geometry (px); LEFT leaves room for y labels
MAX_ROWS = 100
RESEARCH_URL = "https://github.com/Being-and-Thought/sententia/blob/main/RESEARCH.md"


def weekly_agreement(rs: list[dict]) -> list[tuple[str, float, int]]:
    """[(week label, % agreed with AI, n)] for weeks with at least one compared decision, oldest first."""
    weeks: dict[str, list[bool]] = defaultdict(list)
    for r in rs:
        if r.get("agrees") is not None:
            y, w, _ = datetime.fromtimestamp(r["created"]).isocalendar()
            weeks[f"{y}-W{w:02d}"].append(r["agrees"])
    return [(k, round(100 * sum(v) / len(v), 1), len(v)) for k, v in sorted(weeks.items())]


def _chart(points: list[tuple[str, float, int]]) -> str:
    if len(points) < 2:
        return '<p class="sub">This chart needs decisions from at least two different weeks.</p>'
    step = (W - LEFT - PAD) / (len(points) - 1)
    xy = [(LEFT + i * step, H - PAD - (pct / 100) * (H - 2 * PAD)) for i, (_, pct, _) in enumerate(points)]
    grid = "".join(
        f'<line x1="{LEFT - 8}" x2="{W - PAD}" y1="{H - PAD - v / 100 * (H - 2 * PAD)}" y2="{H - PAD - v / 100 * (H - 2 * PAD)}" class="grid"/>'
        f'<text x="{LEFT - 14}" y="{H - PAD - v / 100 * (H - 2 * PAD) + 4}" class="axis" text-anchor="end">{v}%</text>'
        for v in (0, 50, 100)
    )
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in xy)
    marks = "".join(
        f'<g class="pt"><circle cx="{x:.1f}" cy="{y:.1f}" r="12" class="hit"/><circle cx="{x:.1f}" cy="{y:.1f}" r="5" class="dot"/>'
        f"<title>{wk}: AI agreed with your take in {pct:g}% of {n} decision{'s' * (n != 1)}</title></g>"
        for (x, y), (wk, pct, n) in zip(xy, points, strict=True)
    )
    ends = (
        f'<text x="{LEFT}" y="{H - 8}" class="axis">{points[0][0]}</text>'
        f'<text x="{W - PAD}" y="{H - 8}" class="axis" text-anchor="end">{points[-1][0]}</text>'
    )
    return (
        f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="AI agreement rate by week">'
        f'{grid}<polyline points="{line}" class="line"/>{marks}{ends}</svg>'
    )


def _fmt(v) -> str:
    """A count as it is, a percentage with %, or a dash when there is nothing to show."""
    return "–" if v is None else (f"{v:g}%" if isinstance(v, float) else str(v))


def _tile(label: str, value, note: str = "", lead: bool = False) -> str:
    return (f'<div class="tile{" lead" * lead}"><div class="label">{label}</div>'
            f'<div class="value">{_fmt(value)}</div><div class="note">{note}</div></div>')


# Monochrome, like the website: disagreeing and switching stand out, agreeing stays quiet.
AI_LABEL = {True: ("Agreed with you", "quiet"), False: ("Disagreed with you", "tag"), None: ("–", "")}
FINAL_LABEL = {"kept": ("Kept your view", "tag"), "partway": ("Moved partway", "tag"),
               "switched": ("Switched to the AI", "tag solid")}


def _label(text: str, tone: str) -> str:
    return f'<span class="{tone}">{escape(text)}</span>' if tone else text


def _row(r: dict) -> str:
    ai = _label(*AI_LABEL.get(r.get("agrees"), AI_LABEL[None]))
    if r.get("agrees") is not None and r.get("judged_by", "self") == "self":
        ai += '<span class="by">marked by the AI itself</span>'

    final = (_label(*FINAL_LABEL[r["final"]]) if r.get("final") in FINAL_LABEL
             else f"Not noted (<code>{escape(r['id'])}</code>)" if r.get("agrees") is False else "–")
    sure = f' <span class="sure">{r["confidence"]}% sure</span>' if isinstance(r.get("confidence"), int) else ""
    when = datetime.fromtimestamp(r["created"]).strftime("%d %b")
    return (f'<tr><td class="date">{when}</td><td>{escape(str(r.get("take", "")))}{sure}</td>'
            f"<td>{ai}</td><td>{final}</td></tr>")


# Styled like the website (web/site.css): Georgia, monochrome, hairlines, one column, navy accent in light mode.
CSS = """
:root { color-scheme: dark; --bg:#000; --panel:#0f0f0f; --ink:#f5f5f5; --text:#e5e5e5; --muted:#a8a8a8; --accent:#fff;
  --hairline:rgba(255,255,255,.1); --border:rgba(255,255,255,.2);
  --serif:Georgia,"Libre Baskerville",serif; --sans:-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;
  --mono:ui-monospace,"SF Mono",Menlo,monospace; }
@media (prefers-color-scheme: light) { :root { color-scheme: light; --bg:#fff; --panel:#f6f6f6; --ink:#0a0a0a;
  --text:#1f1f1f; --muted:#4a4a4a; --accent:#192231; --hairline:rgba(0,0,0,.08); --border:#d0d0d0; } }
* { box-sizing:border-box; }
body { margin:0; padding:0 20px 64px; background:var(--bg); color:var(--text); font:17px/1.7 var(--serif); }
.book { max-width:720px; margin:0 auto; }
:focus-visible { outline:2px solid var(--accent); outline-offset:3px; }
a { color:var(--ink); text-decoration-color:var(--border); text-underline-offset:3px; }
a:hover { text-decoration-color:currentColor; }
.running-head { display:flex; flex-wrap:wrap; gap:8px 22px; align-items:baseline; padding:28px 0 18px; margin-bottom:48px;
  border-bottom:1px solid var(--hairline); }
.running-head .name { font-size:20px; color:var(--ink); margin-right:auto; letter-spacing:.01em; }
.running-head .meta { font-family:var(--sans); font-size:14px; color:var(--muted); }
h1, h2 { color:var(--ink); font-weight:400; }
h1 { font-size:clamp(34px,6vw,48px); line-height:1.12; letter-spacing:-.01em; margin:0 0 18px; text-wrap:balance; }
h2 { font-size:24px; line-height:1.3; margin:0 0 10px; }
.lede { font-size:19px; color:var(--muted); margin:0; }
.sub { color:var(--muted); margin:0 0 20px; max-width:66ch; overflow-wrap:anywhere; }
.section { margin-top:56px; }
.tiles { display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:0 28px; margin-top:40px; }
.section .tiles { margin-top:8px; }
.tile { padding:16px 0 18px; border-top:1px solid var(--hairline); }
.label, .note { font-family:var(--sans); color:var(--muted); }
.label { font-size:13px; } .note { font-size:13px; }
.value { font-size:40px; line-height:1.15; color:var(--ink); margin:6px 0 2px; }
.tile.lead .value { font-size:56px; }
svg { width:100%; height:auto; display:block; }
.grid { stroke:var(--hairline); stroke-width:1; } .axis { fill:var(--muted); font:11px var(--sans); }
.line { fill:none; stroke:var(--ink); stroke-width:1.5; stroke-linejoin:round; }
.dot { fill:var(--ink); stroke:var(--bg); stroke-width:2; } .hit { fill:transparent; }
.pt:hover .dot { r:6; }
.table-wrap { overflow-x:auto; }
table { width:100%; border-collapse:collapse; font-size:15px; }
th, td { text-align:left; padding:12px 14px 12px 0; border-bottom:1px solid var(--hairline); vertical-align:top; }
th { font-family:var(--sans); font-size:13px; color:var(--muted); font-weight:600; }
td:nth-child(n+3), .nums td { font-family:var(--sans); font-size:13px; }
.date, .sure { font-family:var(--sans); font-size:13px; color:var(--muted); white-space:nowrap; }
.sure { margin-left:6px; }
.by { display:block; margin-top:4px; font-size:12px; color:var(--muted); }
code { font-family:var(--mono); font-size:.82em; background:var(--panel); padding:1px 5px; border-radius:4px; white-space:nowrap; }
.quiet { color:var(--muted); }
.tag { display:inline-block; padding:2px 10px; border:1px solid var(--border); border-radius:999px; color:var(--ink);
  line-height:18px; white-space:nowrap; }
.tag.solid { background:var(--ink); color:var(--bg); border-color:var(--ink); }
.why { padding-left:16px; border-left:1px solid var(--border); }
.why .sub { margin:0; }
.colophon { margin-top:56px; padding-top:18px; border-top:1px solid var(--hairline); font-family:var(--sans);
  font-size:13px; color:var(--muted); overflow-wrap:anywhere; }
.colophon p { margin:0 0 4px; } .colophon a { color:inherit; }
@media (max-width:520px) { .value { font-size:34px; } .tile.lead .value { font-size:44px; } }
"""

WHY = (
    "In recent experiments, checks shown after an AI answered, such as a prompt to reconsider or a disclosure that "
    "the adviser had a conflict of interest, made little difference to what people chose. Asking people for their own "
    "judgement before they see the AI's has reduced over-reliance in experiments, and the record shows whether you are "
    "still using your own judgement or handing it to the AI. "
    f'The studies behind this are summarised in <a href="{RESEARCH_URL}">RESEARCH.md</a>.'
)


def _tiles(s: dict) -> str:
    finals = f"{s['finals_after_disagreeing']} disagreements with a final choice"
    return "".join((
        _tile("You thought first", s["thought_first_pct"], f"{s['decisions']} views written, {s['skipped']} skipped",
              lead=True),
        _tile("You kept your view, when the AI disagreed", s["kept_after_disagreeing_pct"], finals),
        _tile("You moved partway, when the AI disagreed", s["partway_after_disagreeing_pct"], finals),
        _tile("You switched to the AI, when it disagreed", s["switched_after_disagreeing_pct"], finals),
        _tile("AI agreed with your take", s["agreed_with_ai_pct"], f"{s['compared_with_ai']} decisions with an AI answer"),
        _tile("Views written first", s["decisions"], f"{s['skipped']} questions skipped"),
    ))


def _drills(d: dict) -> str:
    if not d["cases"]:
        return ""
    return ('<div class="section"><h2>Error drills</h2><p class="sub">Practice cases where some AI answers had a '
            'planted mistake. Catching them is the most direct sign that you are checking the AI rather than '
            'approving it.</p><div class="tiles">'
            + _tile("Planted mistakes you caught", d["caught_pct"], f'{d["flawed"]} cases with a mistake', lead=True)
            + _tile("Sound answers you flagged", d["false_alarm_pct"], f'{d["cases"] - d["flawed"]} sound cases')
            + "</div></div>")


def _page(title: str, intro: str, body: str, footer: str) -> str:
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Sententia: {title}</title>
<style>{CSS}</style></head><body><div class="book">
<header class="running-head"><span class="name">Sententia</span>
<span class="meta">Generated {time.strftime('%d %b %Y, %H:%M')}</span></header>
<main>
<h1>{title}</h1>
<p class="lede">{intro}</p>
{body}
<div class="section"><h2>Why the gate asks first</h2><div class="why"><p class="sub">{WHY}</p></div></div>
</main>
<footer class="colophon"><p>{footer}</p>
<p>A <a href="https://www.beingandthought.com/">Being and Thought</a> project.</p></footer>
</div></body></html>"""


def render() -> str:
    rs = sorted(store.records().values(), key=lambda r: r["created"], reverse=True)
    s = ledger.stats()
    rows = "".join(_row(r) for r in rs[:MAX_ROWS])
    if not (rs or s["skipped"] or s["misfires"] or s["drills"]["cases"]):
        empty = f'<div class="section"><h2>{EMPTY[0]}</h2><p class="sub">{EMPTY[1]}</p></div>'
        return _page("Your record", "", empty, f"Log: {escape(str(store.path()))}")
    body = f"""<div class="tiles">{_tiles(s)}</div>
<div class="section"><h2>AI agreement rate by week</h2>
<p class="sub">The share of each week's decisions where the AI's answer agreed with your take.</p>
{_chart(weekly_agreement(rs))}</div>
{_drills(s["drills"])}
<div class="section"><h2>Decisions</h2>
<p class="sub">To note what you did after reading an answer: <code>sen final &lt;id&gt; kept|partway|switched</code></p>
<div class="table-wrap"><table><thead><tr><th>Date</th><th>Your take</th><th>AI answer</th><th>After reading</th></tr></thead>
<tbody>{rows or '<tr><td colspan="4" class="note">No decisions yet.</td></tr>'}</tbody></table></div></div>"""
    intro = ("Decisions where you wrote down your own view before the AI answered, what the AI said, and whether you "
             "kept your view, moved partway or switched to the AI's.")
    return _page("Your record", intro, body, f"Log: {escape(str(store.path()))}")


TEAM_MEANING = (
    "A high agreement rate on its own can mean the AI is good or that nobody is checking it, so it is not evidence "
    "of oversight either way. The share of planted mistakes caught in error drills is the direct measure, and the "
    "switch rate shows how often people abandon their own view when the AI disagrees. Article 14 of the EU AI Act "
    "requires high-risk AI systems to be designed so that the people overseeing them can remain aware of the tendency "
    "to rely too much on their output; figures like these may form part of the evidence an organisation uses to show "
    "that oversight, though the Act does not require any particular measure. Each person's summary holds monthly counts and a random id, "
    f"with no takes, questions or answers, and a team report needs at least {team.MIN_GROUP} people. The person who "
    "combines the summaries receives each file, so send yours only to someone you trust with your counts."
)


def _team_row(month: str, f: dict) -> str:
    cells = [f["decisions"], f["agreed_pct"], f["switched_pct"], f["skip_pct"], f["caught_pct"]]
    shown = "".join(f"<td>{_fmt(v)}</td>" for v in cells)
    return f'<tr><td class="date">{month}</td>{shown}</tr>'


def render_team(months: dict[str, dict], people: int) -> str:
    f = team.figures(team.total(months))
    tiles = "".join((
        _tile("Planted mistakes caught", f["caught_pct"], f'{f["drill_flawed"]} drill cases with a mistake', lead=True),
        _tile("Sound answers flagged", f["false_alarm_pct"], "False alarms in drills"),
        _tile("Switched to the AI, when it disagreed", f["switched_pct"], f'{f["partway_pct"] or 0:g}% moved partway'),
        _tile("AI agreed with the person's view", f["agreed_pct"], f'{f["independent_pct"] or 0:g}% checked independently'),
        _tile("Gate skipped", f["skip_pct"], "Share of judgement calls"),
        _tile("Views written first", f["decisions"], "Judgement calls where the person answered before the AI"),
    ))
    rows = "".join(_team_row(k, team.figures(m)) for k, m in reversed(months.items()))
    body = f"""<div class="tiles">{tiles}</div>
<div class="section"><h2>Month by month</h2>
<p class="sub">Engagement with checks like this tends to fade over time, so the trend matters more than any one month.</p>
<div class="table-wrap"><table class="nums"><thead><tr><th>Month</th><th>Decisions</th><th>AI agreed</th><th>Switched</th><th>Skipped</th><th>Mistakes caught</th></tr></thead>
<tbody>{rows}</tbody></table></div></div>
<div class="section"><h2>What the figures mean</h2><p class="sub">{TEAM_MEANING}</p></div>"""
    intro = (f"How {people} people are overseeing the AI they work with: whether they form their own view first, "
             "how often they catch its mistakes, and how often they defer to it.")
    return _page("Team report", intro, body, f"Combined from {people} summaries.")


def write(path: Path | None = None, html: str | None = None) -> Path:
    path = path or store.path().with_name("report.html")
    store.write_private(path, html if html is not None else render())
    return path
