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
RESEARCH_URL = "https://github.com/Joe-Speed/sententia/blob/main/RESEARCH.md"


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


def _calibration(bands: list[dict]) -> str:
    if not any(b["n"] for b in bands):
        return ('<p class="sub">Add how sure you are to a take, for example <code>(70%)</code>, and record the '
                'outcome later. This section then shows whether your confidence matches how often you are right.</p>')
    rows = []
    for b in bands:
        width = b["right_pct"] or 0
        note = f'{b["right_pct"]:g}% right of {b["n"]}' if b["n"] else "no decisions yet"
        note += "" if b["enough"] or not b["n"] else ", too few to read much into"
        rows.append(f'<div class="band"><span class="band-label">{b["band"]} sure</span>'
                    f'<span class="bar"><span style="width:{width}%"></span></span><span class="band-note">{note}</span></div>')
    return "".join(rows)


def _tile(label: str, value, note: str = "", hero: bool = False) -> str:
    v = "–" if value is None else (f"{value:g}%" if isinstance(value, float) else str(value))
    return (f'<div class="tile{" hero" * hero}"><div class="label">{label}</div>'
            f'<div class="value">{v}</div><div class="note">{note}</div></div>')


AI_LABEL = {True: ("Agreed with you", "teal"), False: ("Disagreed with you", "coral"), None: ("–", "")}
FINAL_LABEL = {"kept": ("Kept your view", "teal"), "partway": ("Moved partway", "lilac"),
               "switched": ("Switched to the AI", "coral")}
WIN_LABEL = {"me": ("You were right", "mint"), "ai": ("AI was right", "lilac"),
             "both": ("Both right", ""), "neither": ("Neither right", "")}


def _label(text: str, tone: str) -> str:
    return f'<span class="tag {tone}">{escape(text)}</span>' if tone or text != "–" else text


def _row(r: dict) -> str:
    ai = _label(*AI_LABEL.get(r.get("agrees"), AI_LABEL[None]))
    if r.get("agrees") is not None and r.get("judged_by", "self") == "self":
        ai += ' <span class="sure">marked by the AI itself</span>'

    final = _label(*FINAL_LABEL[r["final"]]) if r.get("final") in FINAL_LABEL else "–"
    outcome = (_label(*WIN_LABEL[r["winner"]]) if r.get("winner") in WIN_LABEL
               else f"No outcome yet (<code>{escape(r['id'])}</code>)")
    sure = f' <span class="sure">{r["confidence"]}% sure</span>' if isinstance(r.get("confidence"), int) else ""
    when = datetime.fromtimestamp(r["created"]).strftime("%d %b")
    return (f'<tr><td class="date">{when}</td><td>{escape(str(r.get("take", "")))}{sure}</td>'
            f"<td>{ai}</td><td>{final}</td><td>{outcome}</td></tr>")


FONTS = ("https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,400;0,9..144,500;1,9..144,400"
         "&family=Manrope:wght@400;500;600;700&family=JetBrains+Mono&display=swap")

CSS = """
:root { color-scheme: light; --bg:#fbf7e9; --card:#fffdf4; --ink:#1d1c19; --ink-2:#5b584f; --line:#1d1c194d; --rule:#1d1c1926;
  --hero:#0e3b44; --hero-ink:#fbf7e9; --series:#0e3b44; --shadow:#1d1c19;
  --teal:#0e3b44; --teal-bg:#d7ebe9; --coral:#8a2e1c; --coral-bg:#ffe1d8; --mint:#1f5133; --mint-bg:#d9f0dd;
  --lilac:#3f2f7a; --lilac-bg:#e8e0ff; --bar:#e3d9ff; --bar-fill:#0e3b44; }
@media (prefers-color-scheme: dark) { :root { color-scheme: dark; --bg:#161512; --card:#201f1b; --ink:#f6f1e1; --ink-2:#b5b0a2;
  --line:#f6f1e140; --rule:#f6f1e11f; --hero:#e3d9ff; --hero-ink:#161512; --series:#f4b04f; --shadow:#000;
  --teal:#a8dcd6; --teal-bg:#173235; --coral:#ffb4a0; --coral-bg:#3a1f18; --mint:#a9dcb4; --mint-bg:#1b2f20;
  --lilac:#d6caff; --lilac-bg:#2a2440; --bar:#2c2a24; --bar-fill:#f4b04f; } }
* { box-sizing:border-box; }
body { margin:0; padding:48px 16px 80px; background:var(--bg); color:var(--ink); font:16px/1.6 Manrope,system-ui,sans-serif; }
main { max-width:820px; margin:auto; }
h1, h2, .value { font-family:Fraunces,Georgia,serif; font-weight:400; letter-spacing:-0.02em; }
h1 { font-size:clamp(40px,8vw,64px); line-height:1.02; margin:12px 0 16px; }
h2 { font-size:clamp(26px,5vw,36px); line-height:1.1; margin:0 0 8px; }
.eyebrow, code, .axis, .date, .sure { font-family:"JetBrains Mono",ui-monospace,monospace; }
.eyebrow { font-size:12px; letter-spacing:.12em; text-transform:uppercase; color:var(--ink-2); }
.sub, .note, .label { color:var(--ink-2); overflow-wrap:anywhere; }
.label, .note { font-size:14px; }
.tiles { display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:12px; margin-top:32px; }
.tile { background:var(--card); border:2px solid var(--line); border-radius:24px; padding:20px; }
.tile.hero { background:var(--hero); color:var(--hero-ink); border-color:var(--shadow); box-shadow:4px 4px 0 0 var(--shadow); }
.tile.hero .label, .tile.hero .note { color:inherit; opacity:.8; }
.value { font-size:clamp(32px,4.5vw,42px); line-height:1.1; margin:8px 0 4px; }
.section { background:var(--card); border:2px solid var(--line); border-radius:40px; padding:32px 24px 24px; margin-top:24px; }
.section > .sub { margin:0 0 20px; }
svg { width:100%; height:auto; display:block; }
.grid { stroke:var(--rule); stroke-width:1; } .axis { fill:var(--ink-2); font-size:11px; }
.line { fill:none; stroke:var(--series); stroke-width:2.5; stroke-linejoin:round; }
.dot { fill:var(--series); stroke:var(--card); stroke-width:2; } .hit { fill:transparent; }
.pt:hover .dot { r:7; }
.band { display:grid; grid-template-columns:7.5em 1fr 13em; gap:12px; align-items:center; padding:8px 0; font-size:15px; }
.bar { height:14px; border-radius:8px; background:var(--bar); overflow:hidden; }
.bar span { display:block; height:100%; background:var(--bar-fill); border-radius:8px; }
.band-note { color:var(--ink-2); font-size:14px; }
@media (max-width:520px) { .band { grid-template-columns:1fr; gap:4px; } }
.table-wrap { overflow-x:auto; }
table { width:100%; border-collapse:collapse; font-size:15px; }
th, td { text-align:left; padding:12px 10px; border-bottom:1px solid var(--rule); vertical-align:top; }
th { color:var(--ink-2); font-weight:600; font-size:13px; }
.date, .sure { font-size:12px; color:var(--ink-2); white-space:nowrap; }
code { font-size:12px; white-space:nowrap; }
.tag { display:inline-block; padding:2px 8px; border:2px solid var(--line); border-radius:8px; background:var(--bg);
  font-size:12px; font-weight:700; line-height:18px; white-space:nowrap; }
.tag.teal { color:var(--teal); background:var(--teal-bg); border-color:transparent; }
.tag.coral { color:var(--coral); background:var(--coral-bg); border-color:transparent; }
.tag.mint { color:var(--mint); background:var(--mint-bg); border-color:transparent; }
.tag.lilac { color:var(--lilac); background:var(--lilac-bg); border-color:transparent; }
a { color:inherit; text-underline-offset:3px; }
.why { background:var(--hero); color:var(--hero-ink); border-color:var(--shadow); box-shadow:4px 4px 0 0 var(--shadow); }
.why .sub { color:inherit; opacity:.85; margin-bottom:0; }
"""

WHY = (
    "Warnings and \"are you sure?\" screens shown after an AI answers barely change what people choose, because by "
    "then they are anchored on the answer. Asking for your own view first is the approach with the best evidence "
    "behind it, and tracking who turned out right shows whether your judgement or the AI's deserves more weight. "
    f'The studies behind this are summarised in <a href="{RESEARCH_URL}">RESEARCH.md</a>.'
)


def _tiles(s: dict) -> str:
    finals = f"{s['finals_after_disagreeing']} disagreements with a final choice"
    return "".join((
        _tile("You thought first", s["thought_first_pct"], f"{s['decisions']} views written, {s['skipped']} skipped",
              hero=True),
        _tile("You kept your view, when the AI disagreed", s["kept_after_disagreeing_pct"], finals),
        _tile("You moved partway, when the AI disagreed", s["partway_after_disagreeing_pct"], finals),
        _tile("You switched to the AI, when it disagreed", s["switched_after_disagreeing_pct"], finals),
        _tile("AI agreed with your take", s["agreed_with_ai_pct"], f"{s['compared_with_ai']} decisions with an AI answer"),
        _tile("Views written first", s["decisions"], f"{s['skipped']} questions skipped"),
    ))


def _outcomes(rs: list[dict], s: dict) -> str:
    """Who turned out right, for people who record outcomes. Optional, so it is left out until there are some."""
    if not s["resolved_disagreements"] and not s["brier_n"]:
        return ""
    disagreed = [r for r in rs if r.get("agrees") is False and "winner" in r]
    ai_right = round(100 * sum(r["winner"] == "ai" for r in disagreed) / len(disagreed), 1) if disagreed else None
    outcomes = f"{s['resolved_disagreements']} disagreements with an outcome"
    return ('<div class="section"><h2>Outcomes you recorded</h2>'
            '<p class="sub">Grouped by how sure you said you were. A good decision can still turn out badly through '
            'luck, so a handful of outcomes says little either way.</p><div class="tiles">'
            + _tile("You were right, when the AI disagreed", s["you_right_when_disagreeing_pct"], outcomes)
            + _tile("AI was right, when it disagreed", ai_right, outcomes)
            + _tile("Calibration score", _score(s["brier"]), _brier_note(s["brier_n"]))
            + f'</div>{_calibration(s["calibration"])}</div>')


def _score(brier: float | None) -> str | None:
    return None if brier is None else f"{brier:.2f}"


def _brier_note(n: int) -> str:
    if not n:
        return "Needs outcomes recorded for takes with how sure you were"
    few = ", too few to read much into" if n < ledger.MIN_BAND_CASES else ""
    return f"0 is perfect and 0.25 is what always saying 50% scores. From {n} decisions{few}"


def _drills(d: dict) -> str:
    if not d["cases"]:
        return ""
    return ('<div class="section"><h2>Error drills</h2><p class="sub">Practice cases where some AI answers had a '
            'planted mistake. Catching them is the most direct sign that you are checking the AI rather than '
            'approving it.</p><div class="tiles">'
            + _tile("Planted mistakes you caught", d["caught_pct"], f'{d["flawed"]} cases with a mistake', hero=True)
            + _tile("Sound answers you flagged", d["false_alarm_pct"], f'{d["cases"] - d["flawed"]} sound cases')
            + "</div></div>")


def _page(title: str, intro: str, body: str, footer: str) -> str:
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="{FONTS}">
<style>{CSS}</style></head><body><main>
<div class="eyebrow">Generated {time.strftime('%d %b %Y, %H:%M')}</div>
<h1>{title}</h1>
<p class="sub">{intro}</p>
{body}
<div class="section why"><h2>Why the gate asks first</h2><p class="sub">{WHY}</p></div>
<p class="sub" style="margin-top:32px;font-size:13px">{footer}</p>
</main></body></html>"""


def render() -> str:
    rs = sorted(store.records().values(), key=lambda r: r["created"], reverse=True)
    s = ledger.stats()
    rows = "".join(_row(r) for r in rs[:MAX_ROWS])
    if not (rs or s["skipped"] or s["misfires"] or s["drills"]["cases"]):
        empty = f'<div class="section"><h2>{EMPTY[0]}</h2><p class="sub">{EMPTY[1]}</p></div>'
        return _page("Sententia report", "", empty, f"Log: {escape(str(store.path()))}")
    body = f"""<div class="tiles">{_tiles(s)}</div>
<div class="section"><h2>AI agreement rate by week</h2>
<p class="sub">The share of each week's decisions where the AI's answer agreed with your take.</p>
{_chart(weekly_agreement(rs))}</div>
{_drills(s["drills"])}
{_outcomes(rs, s)}
<div class="section"><h2>Decisions</h2>
<p class="sub">To record a choice or an outcome: <code>sen final &lt;id&gt; kept|partway|switched</code> and <code>sen resolve &lt;id&gt; me|ai|both|neither</code></p>
<div class="table-wrap"><table><thead><tr><th>Date</th><th>Your take</th><th>AI answer</th><th>After reading</th><th>Outcome</th></tr></thead>
<tbody>{rows or '<tr><td colspan="5" class="note">No decisions yet.</td></tr>'}</tbody></table></div></div>"""
    intro = ("Decisions where you wrote down your own view before the AI answered, what the AI said, whether you "
             "changed your mind, and who turned out to be right.")
    return _page("Sententia report", intro, body, f"Log: {escape(str(store.path()))}")


TEAM_MEANING = (
    "A high agreement rate on its own can mean the AI is good or that nobody is checking it, so it is not evidence "
    "of oversight either way. The share of planted mistakes caught in error drills is the direct measure, and the "
    "switch rate shows how often people abandon their own view when the AI disagrees. Together these are the kind "
    "of evidence Article 14 of the EU AI Act asks for when it requires that the people overseeing a high-risk system "
    "stay aware of the tendency to rely too much on it. Each person's summary holds monthly counts only, with no "
    f"takes, questions or answers, and a team report needs at least {team.MIN_GROUP} people."
)


def _team_row(month: str, f: dict) -> str:
    cells = [f["decisions"], f["agreed_pct"], f["switched_pct"], f["skip_pct"], f["caught_pct"]]
    shown = "".join(f"<td>{'–' if v is None else (f'{v:g}%' if isinstance(v, float) else v)}</td>" for v in cells)
    return f'<tr><td class="date">{month}</td>{shown}</tr>'


def render_team(months: dict[str, dict], people: int) -> str:
    f = team.figures(team.total(months))
    tiles = "".join((
        _tile("Planted mistakes caught", f["caught_pct"], f'{f["drill_flawed"]} drill cases with a mistake', hero=True),
        _tile("Sound answers flagged", f["false_alarm_pct"], "False alarms in drills"),
        _tile("Switched to the AI, when it disagreed", f["switched_pct"], f'{f["partway_pct"] or 0:g}% moved partway'),
        _tile("AI agreed with the person's view", f["agreed_pct"], f'{f["independent_pct"] or 0:g}% checked independently'),
        _tile("Gate skipped", f["skip_pct"], "Share of judgement calls"),
        _tile("Calibration score", _score(f["brier"]), _brier_note(f["scored"])),
    ))
    rows = "".join(_team_row(k, team.figures(m)) for k, m in reversed(months.items()))
    body = f"""<div class="tiles">{tiles}</div>
<div class="section"><h2>Month by month</h2>
<p class="sub">Engagement with checks like this tends to fade over time, so the trend matters more than any one month.</p>
<div class="table-wrap"><table><thead><tr><th>Month</th><th>Decisions</th><th>AI agreed</th><th>Switched</th><th>Skipped</th><th>Mistakes caught</th></tr></thead>
<tbody>{rows}</tbody></table></div></div>
<div class="section"><h2>What the figures mean</h2><p class="sub">{TEAM_MEANING}</p></div>"""
    intro = (f"How {people} people are overseeing the AI they work with: whether they form their own view first, "
             "how often they catch its mistakes, and how often they defer to it.")
    return _page("Sententia team report", intro, body, f"Combined from {people} summaries.")


def write(path: Path | None = None, html: str | None = None) -> Path:
    path = path or store.path().with_name("report.html")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html if html is not None else render())
    return path
