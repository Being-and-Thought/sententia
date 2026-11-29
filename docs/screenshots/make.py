"""Remake the screenshots in this folder from a made-up sample record, never your own:
python3 docs/screenshots/make.py [--keep DIR]

Needs pyte and pillow (pip install pyte pillow), Google Chrome, and the extension built (cd extension && npm run
build). --keep writes the intermediate pages to DIR, to look at them in other sizes or themes.
"""
import html
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import redirect_stdout
from pathlib import Path

import pyte
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
CHROME_TIMEOUT_S = 60
COLS = 66  # terminal width the screens are drawn at
GREY = "\033[38;2;139;148;158m"  # stands in for "dim", which the terminal emulator doesn't track
BG, FG = "#000000", "#f5f5f5"
NAMED = {"default": None, "black": BG, "white": FG}
CROP_MARGIN = 56
DAY = 86400
QUESTION = "Should I accept the startup's offer, or stay where I am?"
VIEW = "Stay, because the startup only has six months of runway and I'd be giving up the pension match."
SAMPLE = [  # question, view, how sure, AI agreed, final choice, days ago
    ("should I accept the startup's offer or stay where I am", "stay, because the startup only has six months of runway", 70, False, "kept", 41),
    ("which of these two flats should we rent", "the cheaper one, because the commute difference is only ten minutes", 80, True, "kept", 38),
    ("should we launch the pricing change in March or wait for Q2", "wait, because support can't absorb it before the hire starts", 60, False, "switched", 33),
    ("is this survey sample big enough to report the regional split", "no, because two regions have fewer than 40 responses", 85, True, "kept", 29),
    ("should I refinance now or wait for the rate decision", "wait, because the fee eats most of the saving", 55, False, "partway", 26),
    ("which candidate should we hire for the analyst role", "Priya, because her case study caught the seasonality", 75, True, "kept", 21),
    ("should I sell the car or keep it another year", "keep it, because it's paid off and reliable", 90, True, "kept", 17),
    ("should we move the team offsite to the spring", "yes, because half the team is away in January", 65, False, "kept", 12),
    ("is the drop in sign-ups a trend or noise", "noise, because it is within last year's weekly range", 50, False, "switched", 6),
    ("should I take the part-time course this term", "not this term, because the deadline overlaps with the audit", 70, True, None, 3),
    ("which supplier should we renew with", "the current one, because switching costs outweigh the 4% saving", 60, None, None, 1),
]
# name, page, window size in CSS pixels, whether to trim the empty space around it
SHOTS = [
    ("terminal-setup", "terminal-setup.html", (760, 1500), True),
    ("terminal-home", "terminal-home.html", (760, 900), True),
    ("terminal-stats", "terminal-stats.html", (760, 1100), True),
    ("terminal-help", "terminal-help.html", (760, 1500), True),
    ("panel", "panel.html", (1100, 860), False),
    ("popup", "popup.html", (380, 1100), True),
    ("welcome", "welcome.html", (1000, 900), False),
    ("report", "report.html", (1200, 1500), False),
    ("team-report", "team-report.html", (1200, 1500), False),
    ("website", "site/index.html", (1200, 1800), False),
]


TEAM_SIZE = 7


def sample_team() -> dict[str, dict]:
    """Made-up monthly totals for a team of TEAM_SIZE, in the shape team.combine() returns."""
    rows = {  # month: decisions, compared, agreed, finals after disagreeing, switched, partway, skips, drill cases
        "2026-08": (120, 113, 90, 23, 5, 3, 28, 30), "2026-09": (116, 109, 74, 33, 10, 4, 20, 30),
        "2026-10": (99, 93, 65, 28, 6, 4, 31, 33), "2026-11": (106, 100, 66, 34, 9, 5, 21, 33),
    }
    months = {}
    for month, (d, c, a, f, s, p, sk, fl) in rows.items():
        months[month] = {"decisions": d, "compared": c, "agreed": a, "independently_judged": c // 2,
                         "finals_after_disagreeing": f, "switched": s, "partway": p, "skips": sk,
                         "drill_flawed": fl, "drill_caught": round(fl * .62), "drill_sound": 28, "drill_false_alarm": 3}
    return months


def sample_events() -> list[dict]:
    now, events = time.time(), []
    for i, (task, take, sure, agrees, final, ago) in enumerate(SAMPLE):
        did, ts = f"d{i:07d}", now - ago * DAY
        events.append({"event": "commit", "id": did, "ts": ts, "task": task, "take": take, "source": "claude-code",
                       "confidence": sure})
        if agrees is not None:
            events.append({"event": "ai", "id": did, "ts": ts + 60, "ai_answer": "", "agrees": agrees, "judged_by": "self"})
        if final:
            events.append({"event": "final", "id": did, "ts": ts + 300, "final": final})
    return events + [{"event": "skip", "id": f"s{i}", "ts": now - i * DAY, "source": "claude-code"} for i in range(3)]


def terminal_page(ansi: str, path: Path) -> None:
    """Play terminal output through a terminal emulator and write what it shows as an HTML page."""
    ansi = ansi.replace("\033[2m", GREY).replace("\r\n", "\n").replace("\n", "\r\n")
    rows = ansi.count("\n") + 4
    screen = pyte.Screen(COLS, rows)
    pyte.Stream(screen).feed(ansi)
    used = max((y for y in range(rows) if screen.display[y].strip()), default=0) + 2
    lines = []
    for y in range(used):
        spans = []
        for x in range(COLS):
            c = screen.buffer[y][x]
            fg = NAMED.get(c.fg, f"#{c.fg}" if len(c.fg) == 6 else None) or FG
            bg = NAMED.get(c.bg, f"#{c.bg}" if len(c.bg) == 6 else None)
            style = f"color:{fg};" + (f"background:{bg};" if bg else "") + ("font-weight:700;" if c.bold else "")
            spans.append(f'<span style="{style}">{html.escape(c.data or " ")}</span>')
        lines.append("".join(spans))
    path.write_text(
        "<!doctype html><meta charset=utf-8><style>html,body{margin:0;background:#ffffff}"
        f".win{{margin:28px;background:{BG};border-radius:10px;border:1px solid #d0d0d0;display:inline-block}}"
        ".bar{height:30px;display:flex;gap:8px;align-items:center;padding-left:14px}"
        ".bar i{width:12px;height:12px;border-radius:50%;background:#333333}"
        f"pre{{margin:0;padding:6px 22px 20px;font:15px/1.45 Menlo,monospace;color:{FG}}}</style>"
        f"<div class=win><div class=bar><i></i><i></i><i></i></div><pre>{chr(10).join(lines)}</pre></div>")


def keys(*pressed: str):
    it = iter(pressed)
    return lambda: next(it)


def terminal_pages(work: Path) -> None:
    from sententia import cli, home, welcome
    welcome.LINE_S = welcome.SPIN_S = 0
    welcome.time.sleep = lambda s: None
    buf = io.StringIO()
    answers = iter(["stay, because the startup only has six months of runway", ""])

    def ask(prompt: str) -> str:
        answer = next(answers)
        buf.write(prompt + answer + "\n")
        return answer

    welcome.interactive(Path.home() / ".claude/settings.json", Path(".claude/settings.json"), lambda p: True, buf,
                        keys(welcome.ENTER), ask)
    terminal_page("$ sen install\n" + buf.getvalue(), work / "terminal-setup.html")
    buf = io.StringIO()
    home.run(buf, keys(welcome.QUIT))
    terminal_page("$ sen\n" + buf.getvalue(), work / "terminal-home.html")
    cli._color = lambda: True
    buf = io.StringIO()
    with redirect_stdout(buf):
        cli.print_stats(cli.ledger.stats())
    terminal_page("$ sen stats\n" + buf.getvalue(), work / "terminal-stats.html")
    terminal_page("$ sen help\n" + welcome.commands(True) + "\n", work / "terminal-help.html")


def fake_chrome(events: list[dict]) -> str:
    """A stand-in for the extension APIs the pages use, holding the sample record."""
    return ("<script>const stored = {events: " + json.dumps(events) + ", enabled: true};"
            "window.chrome = {storage: {local: {"
            "get: async (k) => (k in stored ? {[k]: structuredClone(stored[k])} : {}),"
            "set: async (items) => Object.assign(stored, items), remove: async (k) => { delete stored[k]; }},"
            "onChanged: {addListener: () => {}}},"
            "runtime: {getURL: (p) => p, getManifest: () => ({version: '0.6.0'})}};</script>")


def browser_pages(work: Path, events: list[dict]) -> None:
    ext = ROOT / "extension"
    if not (ext / "build" / "content.js").exists():
        sys.exit("Build the extension first: cd extension && npm run build")
    for name in ("build",):
        shutil.copytree(ext / name, work / name, dirs_exist_ok=True)
    for name in ("panel.css", "welcome.html"):
        shutil.copy(ext / name, work / name)
    popup = (ext / "popup.html").read_text().replace("<head>", "<head>" + fake_chrome(events), 1)
    (work / "popup.html").write_text(popup)
    (work / "panel.html").write_text(MOCK_CHAT.replace("{chrome}", fake_chrome([]))
                                     .replace("{question}", html.escape(QUESTION)).replace("{view}", json.dumps(VIEW)))


# A plain chat page of our own, so the panel isn't shown on someone else's design.
MOCK_CHAT = """<!doctype html><meta charset=utf-8>
<style>
  body { margin: 0; height: 100vh; background: #f7f6f2; font: 16px/1.5 -apple-system, system-ui, sans-serif;
         color: #222; display: flex; flex-direction: column; align-items: center; }
  .chat { flex: 1; width: 680px; }
  .composer { width: 680px; margin-bottom: 36px; background: #fff; border: 1px solid #ddd; border-radius: 22px;
              padding: 14px 18px; display: flex; gap: 12px; align-items: end; }
  .composer div { flex: 1; outline: none; }
  .composer button { border: 0; border-radius: 50%; width: 34px; height: 34px; background: #222; color: #fff; }
</style>
{chrome}
<div class="chat"></div>
<div class="composer"><div contenteditable="true">{question}</div><button type="submit">↑</button></div>
<script src="build/content.js"></script>
<script>
setTimeout(() => {
  document.querySelector("button[type=submit]").click();
  setTimeout(() => {
    const s = document.querySelector("[data-sententia]").shadowRoot;
    s.querySelector("textarea").value = {view};
    [...s.querySelectorAll("[role=radio]")].find((b) => b.textContent === "70%").click();
  }, 200);
}, 300);
</script>"""


def shoot(page: Path, size: tuple[int, int], png: Path, extra: tuple[str, ...] = ()) -> None:
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                    "--virtual-time-budget=3000", "--allow-file-access-from-files", *extra,
                    f"--window-size={size[0]},{size[1]}", f"--screenshot={png}", page.as_uri()],
                   check=True, capture_output=True, timeout=CHROME_TIMEOUT_S)


def trim(png: Path) -> None:
    """Crop to the content plus a margin, judging the background from the bottom-right pixel."""
    im = Image.open(png).convert("RGB")
    bg = Image.new("RGB", im.size, im.getpixel((im.width - 1, im.height - 1)))
    box = ImageChops.difference(im, bg).point(lambda v: 255 if v > 3 else 0).getbbox()
    if box:
        im.crop((0, 0, min(im.width, box[2] + CROP_MARGIN), min(im.height, box[3] + CROP_MARGIN))).save(png, optimize=True)


def build_pages(work: Path) -> None:
    events = sample_events()
    log = work / "log.jsonl"
    log.write_text("".join(json.dumps(e) + "\n" for e in events))
    os.environ["SENTENTIA_LOG"], os.environ["COLUMNS"] = str(log), str(COLS)
    sys.path.insert(0, str(ROOT))
    from sententia import report
    from web import build
    terminal_pages(work)
    browser_pages(work, events)
    report.write(work / "report.html")
    report.write(work / "team-report.html", report.render_team(sample_team(), TEAM_SIZE))
    build.OUT = work / "site"
    build.build()


def main() -> None:
    keep = Path(sys.argv[sys.argv.index("--keep") + 1]) if "--keep" in sys.argv else None
    work = keep or Path(tempfile.mkdtemp())
    work.mkdir(parents=True, exist_ok=True)
    build_pages(work)
    for name, page, size, crop in SHOTS:
        png = OUT / f"{name}.png"
        shoot(work / page, size, png)
        if crop:
            trim(png)
        print(png.relative_to(ROOT))


if __name__ == "__main__":
    main()
