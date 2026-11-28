# Sententia

Sententia asks for your own view before an AI answers a judgement call, then records whether you kept it.

Once you have read an AI's answer, it is hard to know what you would have thought without it. Checks shown afterwards barely help: in a 2026 Behavioural Insights Team trial, an AI recommending an unsuitable fund raised the share choosing it from 21% to 47%, and an "are you sure?" screen made little difference. So Sententia gets your view down first.

<p>
  <img src="https://raw.githubusercontent.com/Being-and-Thought/sententia/main/docs/screenshots/panel.png" alt="The browser panel asking for your view before the message is sent" width="49%">
  <img src="https://raw.githubusercontent.com/Being-and-Thought/sententia/main/docs/screenshots/terminal-home.png" alt="The sen home screen showing how often you wrote your view first" width="49%">
</p>

## How it works

When a prompt looks like a decision, Sententia holds it until you write one line saying what you would do and why. The AI then answers without seeing your view, and you note whether you kept your view, moved partway or switched. Your record shows how often you thought first and what you did when the AI disagreed. It does not score who turned out right.

Work about to be sent or published gets a different check: you write what a critic would attack, and the AI reads it as that critic.

`!skip` sends a prompt straight through, `!learn` asks the AI to teach you the basics first, and `sen off` turns everything off.

## Install

It is not on PyPI yet:

```sh
git clone https://github.com/Being-and-Thought/sententia
pip install -e "./sententia[mcp]"
sen install          # Claude Code hooks
```

- **Browser (ChatGPT and Claude):** `cd sententia/extension && npm ci && npm run build`, then load the `extension` folder unpacked from `chrome://extensions`.
- **Any app:** `SENTENTIA_UPSTREAM=https://api.openai.com sententia-proxy`, then point the app at `http://127.0.0.1:8787/v1`. The proxy hides your view from the model.
- **MCP:** `claude mcp add sententia -- sententia-mcp`.
- **Independent judge (optional):** set `SENTENTIA_JUDGE_URL`, `SENTENTIA_JUDGE_KEY` and `SENTENTIA_JUDGE_MODEL` to any OpenAI-compatible endpoint.

## Use

```
should I accept the startup's offer or stay where I am?
take: stay, because the startup only has six months of runway (70%)
```

```sh
sen                                  # your record
sen final <id> kept|partway|switched # what you did after the answer
sen report                           # your record as a web page
sen drill drills/statistics.json     # spot planted AI mistakes
sen summary me.json                  # counts only, for a team report
sen help                             # everything else
```

Everything stays on your machine. See [PRIVACY.md](PRIVACY.md).

## More

- [RESEARCH.md](RESEARCH.md): the studies behind it
- [DIRECTION.md](DIRECTION.md): where it is going
- [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [code of conduct](CODE_OF_CONDUCT.md)

Not yet done: the extension is only tested against a simulated page, the trigger is a keyword heuristic, and there is no evidence yet that the gate improves decisions.

Apache License 2.0.
