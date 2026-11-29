# Contributing

Open an issue first for anything bigger than a fix.

```sh
pip install -e ".[mcp]" pytest ruff
ruff check . && pytest -q
cd extension && npm ci && npm test
```

If you change `sententia/trigger.py`, run `python3 -m tests.test_extension --write`. Add a test for new behaviour. Report security problems as in [SECURITY.md](SECURITY.md).

The browser extension is not published in the extension stores. A contributor who wants to publish it there can use the zips attached to each release.
