"""The judgement-gate command. Run judgement-gate help to see every command."""
import json
import os
import shutil
import sys
import webbrowser
from pathlib import Path

from . import drill, ledger, report, store, team, welcome


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    cmd, args = (argv[0], argv[1:]) if argv else ("help", [])
    try:
        _run(cmd, args)
    except (KeyError, ValueError) as e:
        sys.exit(f"judgement-gate: {e.args[0] if e.args else e}")
    except (KeyboardInterrupt, EOFError):
        print(f"{welcome.SHOW_CURSOR}\n\n  Stopped. To remove it at any time: judgement-gate uninstall\n")
        sys.exit(130)


def _run(cmd: str, args: list[str]) -> None:
    if cmd in ("help", "-h", "--help"):
        return print(welcome.commands(_color()))
    if cmd == "uninstall":
        path = Path.cwd() / ".claude" / "settings.json" if "--project" in args else claude_settings_path()
        removed = uninstall_hook(path)
        return print(f"{'Turned off and removed' if removed else 'Nothing to remove'} in {welcome.home(path)}.")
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
        return print(f"Saved. {FINAL_SAID[args[1]]}")
    if cmd == "resolve" and len(args) == 2:
        ledger.resolve(*args)
        return print(f"Saved. {WINNER_SAID[args[1]]}")
    if cmd in ("drill", "summary", "team"):
        return _team_command(cmd, args)
    _unknown(cmd)


def _unknown(cmd: str) -> None:
    print(welcome.commands(_color()), file=sys.stderr)
    sys.exit(f"judgement-gate: '{cmd}' isn't a command, or is missing something. The commands are listed above.")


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
    _unknown(cmd)


def print_stats(s: dict) -> None:
    pct = lambda v: "–" if v is None else f"{v:g}%"  # noqa: E731
    rows = [
        ("Decisions", s["decisions"], f"{len(s['unresolved'])} without an outcome" if s["unresolved"] else ""),
        ("AI agreed with you", pct(s["agreed_with_ai_pct"]), ""),
        ("You switched", pct(s["switched_after_disagreeing_pct"]), "when it disagreed"),
        ("You moved partway", pct(s["partway_after_disagreeing_pct"]), "when it disagreed"),
        ("You were right", pct(s["you_right_when_disagreeing_pct"]), "when it disagreed"),
        ("Calibration", "–" if s["brier"] is None else f"{s['brier']:.2f}", "0 is perfect"),
        ("Skipped", s["skipped"], ""),
    ]
    d = s["drills"]
    if d["cases"]:
        rows.append(("Planted mistakes caught", pct(d["caught_pct"]), "in drills"))
    print("Judgement Gate" + ("" if store.enabled() else "  (off, turn on with: judgement-gate on)") + "\n")
    for label, value, note in rows:
        print(f"  {label:<24}{value!s:<6}{note}".rstrip())
    bands = [b for b in s["calibration"] if b["n"]]
    if bands:
        print("\n  Right, by how sure you were")
        for b in bands:
            print(f"  {b['band']:<24}{pct(b['right_pct']):<6}{b['n']} decision{'s' * (b['n'] != 1)}{'' if b['enough'] else ', too few yet'}")
    if s["unresolved"]:
        print(f"\n  Waiting for an outcome: {' '.join(s['unresolved'][:10])}"
              "\n  judgement-gate resolve <id> me|ai|both|neither")


FINAL_SAID = {"kept": "You kept your view.", "partway": "You moved partway towards the AI.",
              "switched": "You switched to the AI's view."}
WINNER_SAID = {"me": "You were right.", "ai": "The AI was right.", "both": "You were both right.",
               "neither": "Neither of you was right."}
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


def uninstall_hook(path: Path) -> bool:
    """Remove this tool's hooks from a Claude Code settings file, keeping everything else.
    Returns False if there was nothing to remove. Backs the old file up to settings.json.bak first."""
    if not path.exists():
        return False
    settings = json.loads(path.read_text())
    hooks = settings.get("hooks") if isinstance(settings, dict) else None
    if not isinstance(hooks, dict):
        return False
    changed = False
    for event in HOOK_EVENTS:
        groups = hooks.get(event)
        if not isinstance(groups, list) or not _has_hook(groups, path, event):
            continue
        kept = []
        for g in groups:  # drop only this tool's entries, so hooks the user added in the same group survive
            if isinstance(g, dict) and isinstance(g.get("hooks"), list):
                g["hooks"] = [h for h in g["hooks"] if not (isinstance(h, dict) and h.get("command") == HOOK_COMMAND)]
                if not g["hooks"]:
                    continue
            kept.append(g)
        if kept:
            hooks[event] = kept
        else:
            del hooks[event]
        changed = True
    if not changed:
        return False
    shutil.copy2(path, path.with_suffix(".json.bak"))
    path.write_text(json.dumps(settings, indent=2) + "\n")
    return True


def _has_hook(groups, path: Path, event: str) -> bool:
    if not isinstance(groups, list):
        raise SystemExit(f"{path}: unexpected shape for hooks.{event}, add the hook by hand (see README)")
    entries = [h for g in groups if isinstance(g, dict) for h in g.get("hooks", [])]
    return HOOK_COMMAND in [h.get("command") for h in entries if isinstance(h, dict)]

if __name__ == "__main__":
    main()
