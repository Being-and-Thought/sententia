# Sententia

Write down your own view before an AI answers a judgement call. Sententia then records whether you kept it.

<p>
  <img src="https://raw.githubusercontent.com/Being-and-Thought/sententia/main/docs/screenshots/panel.png" alt="The browser panel asking for your view first" width="49%">
  <img src="https://raw.githubusercontent.com/Being-and-Thought/sententia/main/docs/screenshots/terminal-home.png" alt="The sen home screen" width="49%">
</p>

## Install

```sh
git clone https://github.com/Being-and-Thought/sententia
pip install -e "./sententia[mcp]"
sen install
```

Browser: `cd sententia/extension && npm ci && npm run build`, then load `extension` unpacked in Chrome.
Any app: `SENTENTIA_UPSTREAM=https://api.openai.com sententia-proxy`, then use `http://127.0.0.1:8787/v1`.
MCP: `claude mcp add sententia -- sententia-mcp`.

## Use

```
should I take the offer or stay?
take: stay, because the startup has six months of runway (70%)
```

`sen` shows your record. `!skip` sends a prompt straight through. `sen off` turns it off.

[Research](RESEARCH.md) · [Direction](DIRECTION.md) · [Privacy](PRIVACY.md) · [Contributing](CONTRIBUTING.md) · Apache 2.0
