"""CLI: judgement-gate stats | list | resolve <id> <me|ai|both|neither>"""
import json
import sys

from . import ledger, store


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    cmd = argv[0] if argv else "stats"
    if cmd == "stats":
        print(json.dumps(ledger.stats(), indent=2))
    elif cmd == "list":
        for did, r in store.records().items():
            print(f"{did}  agrees={r.get('agrees', '?')}  winner={r.get('winner', '-')}  take: {r['take'][:70]}")
    elif cmd == "resolve" and len(argv) == 3:
        ledger.resolve(argv[1], argv[2])
        print(f"resolved {argv[1]} -> {argv[2]}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
