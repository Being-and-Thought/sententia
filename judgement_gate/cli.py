"""CLI: judgement-gate stats [--json] | list | report | resolve <id> <me|ai|both|neither>"""
import json
import sys
import webbrowser

from . import ledger, report, store


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    cmd = argv[0] if argv else "stats"
    if cmd == "stats":
        s = ledger.stats()
        if "--json" in argv:
            return print(json.dumps(s, indent=2))
        pct = lambda v: "–" if v is None else f"{v:g}%"  # noqa: E731
        print(f"""Judgement Gate · your record
  Decisions                          {s['decisions']}  ({len(s['unresolved'])} awaiting an outcome)
  Agreed with the AI                 {pct(s['agreed_with_ai_pct'])}  of {s['compared_with_ai']} compared
  You were right when you disagreed  {pct(s['you_right_when_disagreeing_pct'])}  of {s['resolved_disagreements']} resolved""")
        if s["unresolved"]:
            print(f"\n  Awaiting an outcome: {' '.join(s['unresolved'][:10])}"
                  "\n  judgement-gate resolve <id> me|ai|both|neither   ·   judgement-gate report  for the full page")
    elif cmd == "list":
        for did, r in store.records().items():
            print(f"{did}  agrees={r.get('agrees', '?')}  winner={r.get('winner', '-')}  take: {r['take'][:70]}")
    elif cmd == "report":
        path = report.write()
        print(path)
        webbrowser.open(path.as_uri())
    elif cmd == "resolve" and len(argv) == 3:
        ledger.resolve(argv[1], argv[2])
        print(f"resolved {argv[1]} -> {argv[2]}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
