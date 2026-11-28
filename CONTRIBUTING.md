# Contributing to Sententia

For anything larger than a fix, open an issue first so we can agree it fits [DIRECTION.md](DIRECTION.md).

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

`npm run package` in `extension/` makes the zips for the Chrome Web Store (also used for Edge) and Firefox. `python3 -m web.build` builds the website into `web/_site`, which is published to GitHub Pages on every push to main. To remake the screenshots in `docs/screenshots`, build the extension and run `python3 docs/screenshots/make.py`, which needs `pyte`, `pillow` and Chrome.

Add a test for any new behaviour, and add a line under "Unreleased" in [CHANGELOG.md](CHANGELOG.md) for anything a user would notice.

## How the code is written

Keep changes small, with no new dependencies unless there is no way around one. Every loop and input has a limit, and nothing the user writes leaves their machine unless they choose to send it.

## Drills

A drills file is a JSON list of cases with `id`, `question`, `ai_answer`, `flawed` and `explanation`. Each planted mistake should be one a careful reader could catch, and the explanation should say exactly what is wrong. Include some sound answers too, so the drill also measures false alarms.

## Security and conduct

Report security problems privately, as described in [SECURITY.md](SECURITY.md), rather than in an issue. Everyone taking part is expected to follow the [code of conduct](CODE_OF_CONDUCT.md).

By contributing, you agree that your work is licensed under the Apache License 2.0, as the rest of the project is.
