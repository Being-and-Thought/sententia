"""CLI: judgement-gate stats [--json] | list | report | resolve <id> <me|ai|both|neither> | init"""
import json
import os
import shutil
import sys
import webbrowser
from pathlib import Path

from . import ledger, report, store


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    cmd = argv[0] if argv else "stats"
    if cmd == "stats":
        s = ledger.stats()
        if "--json" in argv:
            return print(json.dumps(s, indent=2))
        pct = lambda v: "–" if v is None else f"{v:g}%"  # noqa: E731
        print(f"""Judgement Gate stats
  Decisions                              {s['decisions']}  ({len(s['unresolved'])} without an outcome yet)
  AI agreed with your take               {pct(s['agreed_with_ai_pct'])}  ({s['compared_with_ai']} decisions with an AI answer)
  You were right, when the AI disagreed  {pct(s['you_right_when_disagreeing_pct'])}  ({s['resolved_disagreements']} disagreements with an outcome)""")
        if s["unresolved"]:
            print(f"\n  Without an outcome: {' '.join(s['unresolved'][:10])}"
                  "\n  Record one: judgement-gate resolve <id> me|ai|both|neither\n  Full report: judgement-gate report")
    elif cmd == "list":
        for did, r in store.records().items():
            print(f"{did}  agrees={r.get('agrees', '?')}  winner={r.get('winner', '-')}  take: {r['take'][:70]}")
    elif cmd == "report":
        path = report.write()
        print(path)
        webbrowser.open(path.as_uri())
    elif cmd == "init":
        path = claude_settings_path()
        added = install_hook(path)
        print(f"{'Added' if added else 'Already installed:'} judgement-gate-hook in {path}")
        print("For the MCP tools too: claude mcp add judgement-gate -- judgement-gate-mcp")
    elif cmd == "resolve" and len(argv) == 3:
        ledger.resolve(argv[1], argv[2])
        print(f"resolved {argv[1]} -> {argv[2]}")
    else:
        sys.exit(__doc__)


HOOK_COMMAND = "judgement-gate-hook"


def claude_settings_path() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude")) / "settings.json"


def install_hook(path: Path) -> bool:
    """Add the UserPromptSubmit hook to a Claude Code settings file, keeping everything else.
    Returns False if it was already there. Backs the old file up to settings.json.bak first."""
    settings = json.loads(path.read_text()) if path.exists() else {}
    hooks = settings.get("hooks", {}) if isinstance(settings, dict) else None
    groups = hooks.get("UserPromptSubmit", []) if isinstance(hooks, dict) else None
    if not isinstance(groups, list):
        raise SystemExit(f"{path}: unexpected shape for hooks.UserPromptSubmit, add the hook by hand (see README)")
    entries = [h for g in groups if isinstance(g, dict) for h in g.get("hooks", [])]
    commands = [h.get("command") for h in entries if isinstance(h, dict)]
    if HOOK_COMMAND in commands:
        return False
    groups.append({"hooks": [{"type": "command", "command": HOOK_COMMAND}]})
    settings.setdefault("hooks", hooks)["UserPromptSubmit"] = groups
    if path.exists():
        shutil.copy2(path, path.with_suffix(".json.bak"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(settings, indent=2) + "\n")
    return True


if __name__ == "__main__":
    main()
