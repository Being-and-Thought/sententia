"""Static HTML report of your record: judgement-gate report. Stdlib only, no JS."""
import time
from collections import defaultdict
from datetime import datetime
from html import escape
from pathlib import Path

from . import ledger, store

W, H, PAD, LEFT = 640, 220, 36, 52  # chart geometry (px); LEFT leaves room for y labels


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
        return '<p class="sub">Not enough data yet. This chart needs decisions from at least two different weeks.</p>'
    step = (W - LEFT - PAD) / (len(points) - 1)
    xy = [(LEFT + i * step, H - PAD - (pct / 100) * (H - 2 * PAD)) for i, (_, pct, _) in enumerate(points)]
    grid = "".join(
        f'<line x1="{LEFT - 8}" x2="{W - PAD}" y1="{H - PAD - v / 100 * (H - 2 * PAD)}" y2="{H - PAD - v / 100 * (H - 2 * PAD)}" class="grid"/>'
        f'<text x="{LEFT - 14}" y="{H - PAD - v / 100 * (H - 2 * PAD) + 4}" class="axis" text-anchor="end">{v}%</text>'
        for v in (0, 50, 100)
    )
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in xy)
    marks = "".join(
        f'<g class="pt"><circle cx="{x:.1f}" cy="{y:.1f}" r="12" class="hit"/><circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" class="dot"/>'
        f"<title>{wk}: AI agreed with your take in {pct:g}% of {n} decision{'s' * (n != 1)}</title></g>"
        for (x, y), (wk, pct, n) in zip(xy, points)
    )
    ends = (
        f'<text x="{LEFT}" y="{H - 8}" class="axis">{points[0][0]}</text>'
        f'<text x="{W - PAD}" y="{H - 8}" class="axis" text-anchor="end">{points[-1][0]}</text>'
    )
    return (
        f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="AI agreement rate by week">'
        f'{grid}<polyline points="{line}" class="line"/>{marks}{ends}</svg>'
    )


def _tile(label: str, value, note: str = "", hero: bool = False) -> str:
    v = "–" if value is None else (f"{value:g}%" if isinstance(value, float) else str(value))
    return (f'<div class="tile{" hero" * hero}"><div class="label">{label}</div>'
            f'<div class="value">{v}</div><div class="note">{note}</div></div>')


def _chip(text: str, kind: str) -> str:
    return f'<span class="chip {kind}">{escape(text)}</span>'


AI_CHIP = {True: ("Agreed with you", "agree"), False: ("Disagreed with you", "disagree"), None: ("–", "plain")}
WIN_CHIP = {"me": ("You were right", "win"), "ai": ("AI was right", "agree"), "both": ("Both right", "plain"), "neither": ("Neither right", "plain")}


def _row(r: dict) -> str:
    ai = _chip(*AI_CHIP[r.get("agrees")])
    outcome = _chip(*WIN_CHIP[r["winner"]]) if "winner" in r else f"No outcome yet (<code>{r['id']}</code>)"
    when = datetime.fromtimestamp(r["created"]).strftime("%d %b")
    return f'<tr><td class="date">{when}</td><td>{escape(r["take"])}</td><td>{ai}</td><td>{outcome}</td></tr>'


FONTS = ("https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400;0,500;1,400"
         "&family=Figtree:wght@400;500;600&family=IBM+Plex+Mono&display=swap")

CSS = """
:root { color-scheme: light; --bg:#f4f1ea; --card:#fffdf8; --hero:#1f2a37; --hero-ink:#f4f1ea;
  --ink:#1f2a37; --ink-2:#4b5563; --rule:#1f2a3726; --series:#2f5d8a;
  --chip-agree:#dbe6f3; --chip-disagree:#f8e0c2; --chip-disagree-ink:#7a3e00; --chip-win:#d9ead8; --chip-win-ink:#1e5631; }
@media (prefers-color-scheme: dark) { :root { color-scheme: dark; --bg:#14181e; --card:#1c2129; --hero:#f4f1ea; --hero-ink:#1f2a37;
  --ink:#f4f1ea; --ink-2:#b8bec7; --rule:#f4f1ea26; --series:#e3a13f;
  --chip-agree:#263a52; --chip-disagree:#55361a; --chip-disagree-ink:#f8e0c2; --chip-win:#22402a; --chip-win-ink:#d9ead8; } }
* { box-sizing:border-box; }
body { margin:0; padding:56px 16px 80px; background:var(--bg); color:var(--ink); font:16px/1.55 Figtree,system-ui,sans-serif; }
main { max-width:760px; margin:auto; }
h1, h2, .value { font-family:"EB Garamond",Georgia,serif; font-weight:400; letter-spacing:-0.01em; }
h1 { font-size:clamp(40px,8vw,60px); line-height:1.02; margin:12px 0 16px; }
h2 { font-size:clamp(26px,5vw,34px); line-height:1.1; margin:64px 0 8px; }
em { font-style:italic; }
.eyebrow, code, .axis, .date { font-family:"IBM Plex Mono",ui-monospace,monospace; }
.eyebrow { font-size:12px; letter-spacing:.12em; text-transform:uppercase; color:var(--ink-2); }
.sub, .note, .label { color:var(--ink-2); overflow-wrap:anywhere; }
.label, .note { font-size:14px; }
.tiles { display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:12px; margin-top:32px; }
.tile { background:var(--card); border:1px solid var(--rule); border-radius:24px; padding:20px; }
.tile.hero { background:var(--hero); color:var(--hero-ink); border-color:transparent; }
.tile.hero .label, .tile.hero .note { color:inherit; opacity:.75; }
.value { font-size:48px; line-height:1.1; margin:8px 0 4px; }
.panel { background:var(--card); border:1px solid var(--rule); border-radius:32px; padding:24px 20px 12px; margin-top:20px; }
svg { width:100%; height:auto; display:block; }
.grid { stroke:var(--rule); stroke-width:1; } .axis { fill:var(--ink-2); font-size:11px; }
.line { fill:none; stroke:var(--series); stroke-width:2; stroke-linejoin:round; }
.dot { fill:var(--series); stroke:var(--card); stroke-width:2; } .hit { fill:transparent; }
.pt:hover .dot { r:6.5; }
.table-wrap { overflow-x:auto; padding:8px 4px; }
table { width:100%; border-collapse:collapse; font-size:15px; }
th, td { text-align:left; padding:12px 10px; border-bottom:1px solid var(--rule); vertical-align:top; }
th { color:var(--ink-2); font-weight:500; font-size:13px; }
.date { font-size:13px; color:var(--ink-2); white-space:nowrap; }
code { font-size:12px; white-space:nowrap; }
.chip { display:inline-block; padding:3px 12px; border-radius:999px; font-size:13px; font-weight:500; white-space:nowrap; background:var(--rule); }
.chip.agree { background:var(--chip-agree); }
.chip.disagree { background:var(--chip-disagree); color:var(--chip-disagree-ink); }
.chip.win { background:var(--chip-win); color:var(--chip-win-ink); }
"""


def render() -> str:
    rs = sorted(store.records().values(), key=lambda r: r["created"], reverse=True)
    s = ledger.stats()
    disagreed = [r for r in rs if r.get("agrees") is False and "winner" in r]
    ai_right = round(100 * sum(r["winner"] == "ai" for r in disagreed) / len(disagreed), 1) if disagreed else None
    rows = "".join(_row(r) for r in rs[:100])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Judgement Gate report</title>
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="{FONTS}">
<style>{CSS}</style></head><body><main>
<div class="eyebrow">Generated {time.strftime('%d %b %Y, %H:%M')}</div>
<h1>Judgement Gate report</h1>
<p class="sub">Decisions where you wrote your own answer before the AI answered.</p>
<div class="tiles">
{_tile("AI agreed with your take", s["agreed_with_ai_pct"], f"{s['compared_with_ai']} decisions with an AI answer", hero=True)}
{_tile("You were right, when the AI disagreed", s["you_right_when_disagreeing_pct"], f"{s['resolved_disagreements']} disagreements with an outcome")}
{_tile("AI was right, when it disagreed", ai_right, f"{s['resolved_disagreements']} disagreements with an outcome")}
{_tile("Decisions", s["decisions"], f"{len(s['unresolved'])} without an outcome yet")}
</div>
<h2>AI agreement rate by week</h2>
<p class="sub">Percentage of each week's decisions where the AI's answer agreed with your take.</p>
<div class="panel">{_chart(weekly_agreement(rs))}</div>
<h2>Decisions</h2>
<p class="sub">To record an outcome: <code>judgement-gate resolve &lt;id&gt; me|ai|both|neither</code></p>
<div class="panel table-wrap"><table><thead><tr><th>Date</th><th>Your take</th><th>AI answer</th><th>Outcome</th></tr></thead>
<tbody>{rows or '<tr><td colspan="4" class="note">No decisions yet.</td></tr>'}</tbody></table></div>
<p class="sub" style="margin-top:32px;font-size:13px">Log: {escape(str(store.path()))}</p>
</main></body></html>"""


def write(path: Path | None = None) -> Path:
    path = path or store.path().with_name("report.html")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render())
    return path
