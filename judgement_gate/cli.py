"""Usage: judgement-gate <command>
  stats [--json]                          your record so far
  list                                    every decision
  report                                  open the HTML report
  final <id> kept|partway|switched        after reading the answer, did you keep your view?
  resolve <id> me|ai|both|neither         once you know the outcome, who was right?
  drill <cases.json>                      practise spotting planted mistakes in AI answers
  summary [<file>]                        your monthly counts for a team report, with no takes or questions
  team <summary.json>...                  combine summaries from at least 5 people into a team report
  on | off                                turn the gate on or off for every tool
  install [--project]                     add the Claude Code hooks (globally, or for this folder only)
"""
import json
import os
import shutil
import sys
import webbrowser
from pathlib import Path

from . import drill, ledger, report, store, team, welcome


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    cmd, args = (argv[0], argv[1:]) if argv else ("stats", [])
    try:
        _run(cmd, args)
    except (KeyError, ValueError) as e:
        sys.exit(f"judgement-gate: {e.args[0] if e.args else e}")


def _run(cmd: str, args: list[str]) -> None:
    if cmd == "stats":
        return print(json.dumps(ledger.stats(), indent=2)) if "--json" in args else print_stats(ledger.stats())
    if cmd == "list":
        for did, r in store.records().items():
            print(f"{did}  agrees={r.get('agrees', '?')}  final={r.get('final', '-')}  "
                  f"winner={r.get('winner', '-')}  take: {r['take'][:70]}")
        return None
    if cmd == "report":
        path = report.write()
        print(path)
        return webbrowser.open(path.as_uri())
    if cmd in ("on", "off"):
        store.set_enabled(cmd == "on")
        return print(f"Judgement Gate is {cmd} for every tool.")
    if cmd in ("install", "init"):
        project = Path.cwd() / ".claude" / "settings.json"
        if not args and _color() and sys.stdin.isatty() and os.name == "posix":
            return welcome.interactive(claude_settings_path(), project, install_hook)
        path = project if "--project" in args else claude_settings_path()
        return print(welcome.message(path, install_hook(path)))
    if cmd == "final" and len(args) == 2:
        ledger.record_final(*args)
        return print(f"recorded {args[0]}: {args[1]}")
    if cmd == "resolve" and len(args) == 2:
        ledger.resolve(*args)
        return print(f"resolved {args[0]} -> {args[1]}")
    if cmd in ("drill", "summary", "team"):
        return _team_command(cmd, args)
    sys.exit(__doc__)


def _team_command(cmd: str, args: list[str]) -> None:
    if cmd == "drill" and len(args) == 1:
        t = drill.run(drill.load(Path(args[0])))
        return print(f"\nCaught {t['caught']} of {t['flawed']} planted mistakes, and flagged "
                     f"{t['false_alarms']} of {t['cases'] - t['flawed']} sound answers.")
    if cmd == "summary" and len(args) <= 1:
        text = json.dumps(team.summary(), indent=2)
        if not args:
            return print(text)
        Path(args[0]).write_text(text + "\n")
        return print(f"Wrote {args[0]}. It holds monthly counts only, with no takes, questions or answers.")
    if cmd == "team" and args:
        months = team.combine(team.load([Path(a) for a in args]))
        path = report.write(store.path().with_name("team-report.html"), report.render_team(months, len(args)))
        print(path)
        return webbrowser.open(path.as_uri())
    sys.exit(__doc__)


def print_stats(s: dict) -> None:
    pct = lambda v: "–" if v is None else f"{v:g}%"  # noqa: E731
    print(f"""Judgement Gate stats{'' if store.enabled() else ' (the gate is off: judgement-gate on)'}
  Decisions                              {s['decisions']}  ({len(s['unresolved'])} without an outcome yet)
  AI agreed with your take               {pct(s['agreed_with_ai_pct'])}  ({s['compared_with_ai']} decisions with an AI answer)
  You switched, when the AI disagreed    {pct(s['switched_after_disagreeing_pct'])}  ({s['finals_after_disagreeing']} disagreements where you recorded a final choice)
  You moved partway, when it disagreed   {pct(s['partway_after_disagreeing_pct'])}
  You were right, when the AI disagreed  {pct(s['you_right_when_disagreeing_pct'])}  ({s['resolved_disagreements']} disagreements with an outcome)
  Calibration score                      {'–' if s['brier'] is None else f"{s['brier']:.2f}"}  (0 is perfect, 0.25 is always saying 50%, from {s['brier_n']} decisions)
  Skipped                                {s['skipped']}""")
    d = s["drills"]
    if d["cases"]:
        print(f"  Error drills                           caught {pct(d['caught_pct'])} of planted mistakes, "
              f"flagged {pct(d['false_alarm_pct'])} of sound answers")
    bands = [b for b in s["calibration"] if b["n"]]
    if bands:
        print("\n  How often your take was right, by how sure you said you were")
        for b in bands:
            few = "" if b["enough"] else ", too few to read much into"
            print(f"    {b['band']:<8} {pct(b['right_pct'])}  ({b['n']} decisions{few})")
    if s["unresolved"]:
        print(f"\n  Without an outcome: {' '.join(s['unresolved'][:10])}"
              "\n  Record one: judgement-gate resolve <id> me|ai|both|neither\n  Full report: judgement-gate report")


HOOK_COMMAND = "judgement-gate-hook"


def _color() -> bool:
    return sys.stdout.isatty() and "NO_COLOR" not in os.environ and os.environ.get("TERM") != "dumb"


def claude_settings_path() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude")) / "settings.json"


# Gate prompts, remind about outcomes when a session starts, and send answers to the independent judge if set up.
HOOK_EVENTS = ("UserPromptSubmit", "SessionStart", "Stop")


def install_hook(path: Path) -> bool:
    """Add the hook for each of HOOK_EVENTS to a Claude Code settings file, keeping everything else.
    Returns False if nothing needed adding. Backs the old file up to settings.json.bak first."""
    settings = json.loads(path.read_text()) if path.exists() else {}
    hooks = settings.setdefault("hooks", {}) if isinstance(settings, dict) else None
    if not isinstance(hooks, dict):
        raise SystemExit(f"{path}: unexpected shape for hooks, add the hook by hand (see README)")
    missing = [e for e in HOOK_EVENTS if not _has_hook(hooks.get(e, []), path, e)]
    for event in missing:
        hooks.setdefault(event, []).append({"hooks": [{"type": "command", "command": HOOK_COMMAND}]})
    if not missing:
        return False
    if path.exists():
        shutil.copy2(path, path.with_suffix(".json.bak"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(settings, indent=2) + "\n")
    return True


def _has_hook(groups, path: Path, event: str) -> bool:
    if not isinstance(groups, list):
        raise SystemExit(f"{path}: unexpected shape for hooks.{event}, add the hook by hand (see README)")
    entries = [h for g in groups if isinstance(g, dict) for h in g.get("hooks", [])]
    return HOOK_COMMAND in [h.get("command") for h in entries if isinstance(h, dict)]

if __name__ == "__main__":
    main()
