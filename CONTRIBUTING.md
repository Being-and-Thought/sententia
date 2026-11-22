# Contributing to Sententia

Thank you for helping. Sententia is a small project, so the best first step for anything larger than a fix is to open an issue and describe what you have in mind, which saves building something that doesn't fit the direction set out in [DIRECTION.md](DIRECTION.md).

## Setting up

You need Python 3.11 or later and Node 22.18 or later.

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[mcp]" pytest ruff
cd extension && npm ci && npm test
```

To try the extension, run `npm run build` in `extension/`, then load the `extension` folder as an unpacked extension from `chrome://extensions` with developer mode on.

## Before you open a pull request

Run the same checks as CI:

```sh
ruff check .
pytest -q
cd extension && npm test
```

The Python core and the extension's TypeScript core must agree, and the tests check this. If you change the trigger rules in `sententia/trigger.py`, run `python3 -m tests.test_extension --write` to regenerate `extension/src/rules.ts`. If you change how stats or summaries are counted, change both sides.

Add a test for any new behaviour, and add a line under "Unreleased" in [CHANGELOG.md](CHANGELOG.md) for anything a user would notice.

## How the code is written

Keep changes small and readable, with no new dependencies unless there is no reasonable way around one. Every loop and input has a limit, errors are handled where they happen, and nothing the user writes leaves their machine unless they choose to send it. Text people see should be plain and short.

## Drills

New drill sets are very welcome. A drills file is a JSON list of cases with `id`, `question`, `ai_answer`, `flawed` and `explanation`. Each planted mistake should be one a careful reader could catch, and the explanation should say exactly what is wrong. Include some sound answers too, so the drill also measures false alarms.

## Security and conduct

Report security problems privately, as described in [SECURITY.md](SECURITY.md), rather than in an issue. Everyone taking part is expected to follow the [code of conduct](CODE_OF_CONDUCT.md).

By contributing, you agree that your work is licensed under the Apache License 2.0, as the rest of the project is.
