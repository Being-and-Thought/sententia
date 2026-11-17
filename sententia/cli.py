"""The sen command. Run sen help to see every command."""
import json
import os
import shutil
import sys
import webbrowser
from pathlib import Path

from . import drill, home, ledger, prompts, report, store, team, welcome


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    cmd, args = (argv[0], argv[1:]) if argv else ("home", [])
    try:
        _run(cmd, args)
    except (KeyError, ValueError) as e:
        sys.exit(welcome.done(str(e.args[0] if e.args else e), color=_color(), mark="✗"))
    except (KeyboardInterrupt, EOFError):
        print(f"{welcome.SHOW_CURSOR}\n\n  Stopped. To remove it at any time: sen uninstall\n")
        sys.exit(130)


def _interactive() -> bool:
    return _color() and sys.stdin.isatty() and os.name in ("posix", "nt")


def _run(cmd: str, args: list[str]) -> None:
    if cmd == "home":
        return home.run() if _interactive() else print(home.summary())
    if cmd in ("help", "-h", "--help"):
        return print(welcome.commands(_color()))
    if cmd in ("version", "-V", "--version"):
        return print(f"sententia-ai {welcome.installed_version()}")
    if cmd in ("import", "delete", "clear"):
        return _record_command(cmd, args)
    if cmd == "uninstall":
        path = Path.cwd() / ".claude" / "settings.json" if "--project" in args else claude_settings_path()
        removed = uninstall_hook(path)
        if not removed:
            return print(welcome.done("Nothing to remove", f"Sententia isn't in {welcome.home(path)}.", _color(), "·"))
        return print(welcome.done("Removed from Claude Code",
                                  f"Your previous settings are kept at {welcome.home(path.with_suffix('.json.bak'))}.\n"
                                  "To turn it back on: sen install", _color()))
    if cmd == "stats":
        return print(json.dumps(ledger.stats(), indent=2)) if "--json" in args else print_stats(ledger.stats())
    if cmd == "list":
        return print_list(store.records())
    if cmd == "report":
        path = report.write()
        print(welcome.done("Report opened in your browser", str(path), _color()))
        return webbrowser.open(path.as_uri())
    if cmd in ("on", "off"):
        store.set_enabled(cmd == "on")
        note = "It applies to every tool." if cmd == "on" else "To turn it back on: sen on"
        return print(welcome.done(f"Sententia is {cmd}", note, _color()))
    if cmd in ("install", "init"):
        project = Path.cwd() / ".claude" / "settings.json"
        if not args and _interactive():
            return welcome.interactive(claude_settings_path(), project, install_hook)
        path = project if "--project" in args else claude_settings_path()
        return print(welcome.message(path, install_hook(path), _color()))
    if cmd == "final" and len(args) == 2:
        ledger.record_final(*args)
        return print(welcome.done("Saved", FINAL_SAID[args[1]], _color()))
    if cmd == "resolve" and len(args) == 2:
        ledger.resolve(*args)
        return print(welcome.done("Saved", WINNER_SAID[args[1]], _color()))
    if cmd in ("drill", "summary", "team"):
        return _team_command(cmd, args)
    _unknown(cmd)


def _record_command(cmd: str, args: list[str]) -> None:
    if cmd == "import" and len(args) == 1:
        added = store.merge(Path(args[0]).expanduser())
        n = len(store.records())
        return print(welcome.done(f"Added {added} event{'s' * (added != 1)}",
                                  f"Your record now has {n} decision{'s' * (n != 1)}. Anything already in it was skipped.",
                                  _color()))
    if cmd == "delete" and len(args) == 1:
        ledger.delete(args[0])
        return print(welcome.done("Deleted", f"Decision {args[0]} is no longer in your record.", _color()))
    if cmd == "clear" and args in ([], ["--yes"]):
        if not args and not _confirm_clear():
            return print(welcome.done("Nothing was deleted", "", _color(), "·"))
        store.clear()
        return print(welcome.done("Your record is deleted", f"Removed {welcome.home(store.path())} and the reports made "
                                  "from it. Sententia is still installed.", _color()))
    _unknown(cmd)


def _confirm_clear() -> bool:
    if not sys.stdin.isatty():
        raise ValueError("To delete your record without a terminal, run: sen clear --yes")
    n = len(store.records())
    print(welcome.done(f"This deletes all {n} decision{'s' * (n != 1)} in your record", "It can't be undone.",
                       _color(), "✗"))
    return input("\n  Type delete to confirm: ").strip().lower() == "delete"


def _unknown(cmd: str) -> None:
    print(welcome.commands(_color()), file=sys.stderr)
    sys.exit(welcome.done(f"'{cmd}' isn't a command, or is missing something", "The commands are listed above.",
                          _color(), "✗"))


def _team_command(cmd: str, args: list[str]) -> None:
    if cmd == "drill" and len(args) == 1:
        t = drill.run(drill.load(Path(args[0])))
        return print(welcome.done(f"Caught {t['caught']} of {t['flawed']} planted mistakes",
                                  f"Flagged {t['false_alarms']} of {t['cases'] - t['flawed']} sound answers by mistake.",
                                  _color()))
    if cmd == "summary" and len(args) <= 1:
        text = json.dumps(team.summary(), indent=2)
        if not args:
            return print(text)
        Path(args[0]).write_text(text + "\n")
        return print(welcome.done(f"Wrote {args[0]}", "Monthly counts only, with no takes, questions or answers.",
                                  _color()))
    if cmd == "team" and args:
        months = team.combine(team.load([Path(a) for a in args]))
        path = report.write(store.path().with_name("team-report.html"), report.render_team(months, len(args)))
        print(welcome.done("Team report opened in your browser", str(path), _color()))
        return webbrowser.open(path.as_uri())
    _unknown(cmd)


def print_list(records: dict[str, dict]) -> None:
    if not records:
        return print(welcome.done("No decisions yet", "They appear here once the gate has asked for your view.", _color(), "·"))
    agreed = {True: "agreed", False: "disagreed", None: "–"}
    print(f"\n  {'Id':<10}{'AI':<11}{'You':<10}{'Who was right':<15}Your view")
    for did, r in records.items():
        print(f"  {did:<10}{agreed.get(r.get('agrees'), '–'):<11}{r.get('final', '–'):<10}"
              f"{r.get('winner', '–'):<15}{str(r.get('take', ''))[:40]}")
    return print()


def print_stats(s: dict) -> None:
    if not (s["decisions"] or s["skipped"] or s["misfires"] or s["drills"]["cases"]):
        return print(welcome.done(*prompts.EMPTY, _color(), "·") + "\n")
    pct = lambda v: "–" if v is None else f"{v:g}%"  # noqa: E731
    rows = [
        ("Views written first", s["decisions"], ""),
        ("Thought first", pct(s["thought_first_pct"]), f"{s['skipped']} skipped"),
        ("Kept your view", pct(s["kept_after_disagreeing_pct"]), "when the AI disagreed"),
        ("Moved partway", pct(s["partway_after_disagreeing_pct"]), "when the AI disagreed"),
        ("Switched to the AI", pct(s["switched_after_disagreeing_pct"]), "when the AI disagreed"),
        ("AI agreed with you", pct(s["agreed_with_ai_pct"]), ""),
    ]
    if s["misfires"]:
        rows.append(("Not judgement calls", s["misfires"], "times the gate asked when it shouldn't"))
    d = s["drills"]
    if d["cases"]:
        rows.append(("Planted mistakes caught", pct(d["caught_pct"]), "in drills"))
    title = welcome.BOLD + "Sententia" + welcome.RESET if _color() else "Sententia"
    print(f"\n  {title}" + ("" if store.enabled() else "  (off, turn on with: sen on)") + "\n")
    _rows(rows)
    if s["resolved_disagreements"] or s["brier_n"]:
        print("\n  Outcomes you recorded")
        _rows([("You were right", pct(s["you_right_when_disagreeing_pct"]), "when the AI disagreed"),
               ("Calibration", "–" if s["brier"] is None else f"{s['brier']:.2f}", "0 is perfect")])
        for b in (b for b in s["calibration"] if b["n"]):
            few = "" if b["enough"] else ", too few yet"
            _rows([(f"{b['band']} sure", pct(b["right_pct"]), f"right, of {b['n']}{few}")])
    print()


def _rows(rows: list[tuple]) -> None:
    for label, value, note in rows:
        print(f"  {label:<24}{value!s:<7}{note}".rstrip())


FINAL_SAID = {"kept": "You kept your view.", "partway": "You moved partway towards the AI.",
              "switched": "You switched to the AI's view."}
WINNER_SAID = {"me": "You were right.", "ai": "The AI was right.", "both": "You were both right.",
               "neither": "Neither of you was right."}
HOOK_COMMAND = "sententia-hook"


def _color() -> bool:
    return sys.stdout.isatty() and "NO_COLOR" not in os.environ and os.environ.get("TERM") != "dumb"


def claude_settings_path() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude")) / "settings.json"


# Gate prompts, remind about outcomes when a session starts, and send answers to the independent judge if set up.
HOOK_EVENTS = ("UserPromptSubmit", "Stop")


def install_hook(path: Path) -> bool:
    """Add the hook for each of HOOK_EVENTS to a Claude Code settings file, keeping everything else.
    Returns False if nothing changed. Backs the old file up first."""
    settings = json.loads(path.read_text()) if path.exists() else {}
    hooks = settings.setdefault("hooks", {}) if isinstance(settings, dict) else None
    if not isinstance(hooks, dict):
        raise SystemExit(f"{path}: unexpected shape for hooks, add the hook by hand (see README)")
    stale = _drop(hooks, path, (HOOK_COMMAND,), [e for e in hooks if e not in HOOK_EVENTS])  # events no longer used
    missing = [e for e in HOOK_EVENTS if not _has_hook(hooks.get(e, []), path, e)]
    for event in missing:
        hooks.setdefault(event, []).append({"hooks": [{"type": "command", "command": HOOK_COMMAND}]})
    if not missing and not stale:
        return False
    _save(path, settings)
    return True


def uninstall_hook(path: Path) -> bool:
    """Remove this tool's hooks from a Claude Code settings file, keeping everything else.
    Returns False if there was nothing to remove. Backs the old file up first."""
    if not path.exists():
        return False
    settings = json.loads(path.read_text())
    hooks = settings.get("hooks") if isinstance(settings, dict) else None
    if not isinstance(hooks, dict) or not _drop(hooks, path, (HOOK_COMMAND,), list(hooks)):
        return False
    _save(path, settings)
    return True


def _drop(hooks: dict, path: Path, commands: tuple[str, ...], events: list[str]) -> bool:
    """Remove hook entries running any of commands from events, leaving the user's own hooks in the same groups.
    True if any were removed."""
    changed = False
    for event in events:
        groups = hooks.get(event)
        if groups is None:
            continue
        if not isinstance(groups, list):
            raise SystemExit(f"{path}: unexpected shape for hooks.{event}, edit it by hand (see README)")
        kept = []
        for g in groups:
            if isinstance(g, dict) and isinstance(g.get("hooks"), list):
                left = [h for h in g["hooks"] if not (isinstance(h, dict) and h.get("command") in commands)]
                changed |= len(left) != len(g["hooks"])
                if not left:
                    continue
                g["hooks"] = left
            kept.append(g)
        if kept:
            hooks[event] = kept
        else:
            del hooks[event]
    return changed


def _save(path: Path, settings: dict) -> None:
    if path.exists():
        shutil.copy2(path, path.with_suffix(".json.bak"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(settings, indent=2) + "\n")


def _has_hook(groups, path: Path, event: str) -> bool:
    if not isinstance(groups, list):
        raise SystemExit(f"{path}: unexpected shape for hooks.{event}, add the hook by hand (see README)")
    entries = [h for g in groups if isinstance(g, dict) for h in g.get("hooks", [])]
    return HOOK_COMMAND in [h.get("command") for h in entries if isinstance(h, dict)]


if __name__ == "__main__":
    main()
