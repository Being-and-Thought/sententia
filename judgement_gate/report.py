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
        return '<p class="muted">The trend appears once you have compared decisions in two different weeks.</p>'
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
        f"<title>{wk}: agreed with the AI on {pct}% of {n} decision{'s' * (n != 1)}</title></g>"
        for (x, y), (wk, pct, n) in zip(xy, points)
    )
    ends = (
        f'<text x="{LEFT}" y="{H - 8}" class="axis">{points[0][0]}</text>'
        f'<text x="{W - PAD}" y="{H - 8}" class="axis" text-anchor="end">{points[-1][0]}</text>'
    )
    return (
        f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Weekly share of decisions where you agreed with the AI">'
        f'{grid}<polyline points="{line}" class="line"/>{marks}{ends}</svg>'
    )


def _tile(label: str, value, note: str = "") -> str:
    v = "–" if value is None else (f"{value}%" if isinstance(value, float) else str(value))
    return f'<div class="tile"><div class="label">{label}</div><div class="value">{v}</div><div class="muted">{note}</div></div>'


def _row(r: dict) -> str:
    ai = {True: "Agreed", False: "Disagreed", None: "–"}[r.get("agrees")]
    outcome = escape(r["winner"]) if "winner" in r else f"<code>resolve {r['id']}</code>"
    when = datetime.fromtimestamp(r["created"]).strftime("%d %b")
    return f"<tr><td>{when}</td><td>{escape(r['take'])}</td><td>{ai}</td><td>{outcome}</td></tr>"


def render() -> str:
    rs = sorted(store.records().values(), key=lambda r: r["created"], reverse=True)
    s = ledger.stats()
    disagreed = [r for r in rs if r.get("agrees") is False and "winner" in r]
    ai_right = round(100 * sum(r["winner"] in ("ai", "both") for r in disagreed) / len(disagreed), 1) if disagreed else None
    rows = "".join(_row(r) for r in rs[:100])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Judgement Gate record</title>
<style>
:root {{ color-scheme: light; --surface:#fcfcfb; --ink:#0b0b0b; --ink-2:#52514e; --rule:#e4e3df; --series:#2a78d6; }}
@media (prefers-color-scheme: dark) {{ :root {{ color-scheme: dark; --surface:#1a1a19; --ink:#f0efec; --ink-2:#c3c2b7; --rule:#34332f; --series:#3987e5; }} }}
body {{ margin:0; padding:32px 16px; background:var(--surface); color:var(--ink); font:15px/1.5 system-ui,sans-serif; }}
main {{ max-width:720px; margin:auto; }}
h1 {{ font-size:22px; margin:0 0 4px; }} h2 {{ font-size:16px; margin:32px 0 4px; }}
.muted, .label {{ color:var(--ink-2); font-size:13px; overflow-wrap:anywhere; }}
.tiles {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:12px; margin-top:20px; }}
.tile {{ border:1px solid var(--rule); border-radius:8px; padding:12px; }}
.value {{ font-size:26px; font-weight:600; }}
svg {{ width:100%; height:auto; }}
.grid {{ stroke:var(--rule); stroke-width:1; }} .axis {{ fill:var(--ink-2); font-size:11px; }}
.line {{ fill:none; stroke:var(--series); stroke-width:2; }}
.dot {{ fill:var(--series); stroke:var(--surface); stroke-width:2; }} .hit {{ fill:transparent; }}
.pt:hover .dot {{ r:6.5; }}
.table-wrap {{ overflow-x:auto; }}
table {{ width:100%; border-collapse:collapse; font-size:13px; }}
th, td {{ text-align:left; padding:6px 8px; border-bottom:1px solid var(--rule); vertical-align:top; }}
th {{ color:var(--ink-2); font-weight:500; }} code {{ font-size:12px; white-space:nowrap; }}
</style></head><body><main>
<h1>Your judgement record</h1>
<p class="muted">Generated {time.strftime('%d %b %Y, %H:%M')} from {escape(str(store.path()))}</p>
<div class="tiles">
{_tile("Decisions", s["decisions"], f"{len(s['unresolved'])} awaiting an outcome")}
{_tile("Agreed with the AI", s["agreed_with_ai_pct"], f"of {s['compared_with_ai']} compared")}
{_tile("You were right when you disagreed", s["you_right_when_disagreeing_pct"], f"of {s['resolved_disagreements']} resolved")}
{_tile("AI was right when you disagreed", ai_right, "so consider deferring more" if (ai_right or 0) > 60 else "")}
</div>
<h2>Agreement with the AI, by week</h2>
<p class="muted">A rising line can mean you're deferring more. Check it against who turned out to be right.</p>
{_chart(weekly_agreement(rs))}
<h2>Decisions</h2>
<div class="table-wrap"><table><thead><tr><th>Date</th><th>Your take</th><th>AI</th><th>Who was right <span class="muted">(pending: <code>judgement-gate resolve &lt;id&gt; me|ai|both|neither</code>)</span></th></tr></thead>
<tbody>{rows or '<tr><td colspan="4" class="muted">No decisions yet.</td></tr>'}</tbody></table></div>
</main></body></html>"""


def write(path: Path | None = None) -> Path:
    path = path or store.path().with_name("report.html")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render())
    return path
