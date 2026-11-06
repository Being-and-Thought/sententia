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
    elif cmd == "resolve" and len(argv) == 3:
        ledger.resolve(argv[1], argv[2])
        print(f"resolved {argv[1]} -> {argv[2]}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
