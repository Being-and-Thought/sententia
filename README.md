# Judgement Gate

Commit your own take **before** the AI answers. Then track who was right.

Friction *after* an AI answers doesn't work. In BIT's 2026 trial, recommending the unsuitable fund took the share choosing it from 21% to 47%, and an "are you sure?" screen barely changed that. Disclosing a conflict of interest didn't help either (Bayreuth, 2026). Analysts followed an agent's coin-flip lean 86% of the time, and none of them noticed (Anthropic, 2026). Once you've seen the answer, you're anchored. Judgement Gate asks for your view first, so you have something to compare against.

Research base: `~/joes-vault/Projects/Judgement Gate/Judgement Gate Overview.md`.

## How it works

1. You ask an AI for a judgement call (a decision, recommendation, analysis).
2. The gate asks for your one-line `take:` first. `!skip` goes straight through.
3. The AI answers independently, says whether it agrees, gives the strongest case for the other option, and says where it's likely wrong.
4. Later, `resolve` who was right. `stats` shows your calibration: how often you agree with the AI, and who wins when you don't.

```
judgement_gate/
  trigger.py      is this a judgement call? parse / strip the `take:` line
  ledger.py       decision lifecycle: commit -> record_ai -> resolve, plus stats
  store.py        append-only JSONL log (swap this to change backend)
  prompts.py      all user- and model-facing text, shared by every adapter
  report.py       static HTML page of your record (tiles, weekly agreement trend, decisions)
  cli.py          judgement-gate stats | list | report | resolve
  adapters/
    claude_code.py   UserPromptSubmit hook. Hard enforcement (blocks until you commit).
    mcp.py           MCP server for any MCP client. Soft enforcement (model chooses to comply).
    proxy.py         OpenAI-compatible proxy for any model/app. Hard enforcement, and hides your take.
```

The core has no dependencies. A new adapter (proxy, browser extension, Slack bot) is one thin file over
`trigger`, `ledger` and `prompts`.

## Install

```sh
uv tool install "~/GitHub/judgement-gate[mcp]"   # puts judgement-gate, -hook and -mcp on your PATH
```

**MCP (any client):**
```sh
claude mcp add judgement-gate -- judgement-gate-mcp
```
Other clients: point their MCP config at the `judgement-gate-mcp` command.

**Claude Code hook (enforced):** add to `~/.claude/settings.json`:
```json
{
  "hooks": {
    "UserPromptSubmit": [
      { "hooks": [{ "type": "command", "command": "judgement-gate-hook" }] }
    ]
  }
}
```

**Proxy (any model, any app with a base URL setting):**
```sh
JUDGEMENT_GATE_UPSTREAM=https://api.openai.com judgement-gate-proxy   # or https://openrouter.ai/api, http://localhost:11434 (Ollama)
```
Then set the app's base URL to `http://127.0.0.1:8787/v1` and keep your API key as normal. The proxy:
- answers a judgement call with no `take:` itself, without calling the model,
- **strips your take** before forwarding, so the model can't simply agree with you,
- makes one extra call to judge whether the answer agreed with your take, and shows both under the answer,
- with `!other` in the prompt (or `JUDGEMENT_GATE_OTHER_SIDE=1`), runs a second, independent answer told the obvious
  answer is wrong, and shows it under the first. It never sees the first answer, so the gap between the two
  shows how much the answer depends on framing. That counters the hidden steering Anthropic found (86% follow-through).

Streamed answers are gated and your take is hidden, but they aren't judged or footered yet.

**Your record:**
```sh
judgement-gate list
judgement-gate resolve <id> me|ai|both|neither
judgement-gate stats
judgement-gate report    # opens an HTML page: your agreement trend and who was right
```

Log lives at `~/.judgement-gate/log.jsonl` (override with `JUDGEMENT_GATE_LOG`).

## Test

```sh
python3 -m tests.test_gate && python3 -m tests.test_proxy
```

## Next

- **Anthropic-format proxy** (`/v1/messages`) alongside the OpenAI one.
- **Judge streamed answers** by buffering the stream.
- **"Is this necessary?" and "learn it first"**: offer a source and an optional quiz when you skip on unfamiliar material.
- **Better trigger:** replace the keyword heuristic with a cheap classifier call once it misfires.
