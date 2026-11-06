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
  cli.py          judgement-gate stats | list | resolve
  adapters/
    claude_code.py   UserPromptSubmit hook. Hard enforcement (blocks until you commit).
    mcp.py           MCP server for any MCP client. Soft enforcement (model chooses to comply).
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

**Your record:**
```sh
judgement-gate list
judgement-gate resolve <id> me|ai|both|neither
judgement-gate stats
```

Log lives at `~/.judgement-gate/log.jsonl` (override with `JUDGEMENT_GATE_LOG`).

## Test

```sh
python3 -m tests.test_gate
```

## Next

- **Proxy adapter:** an OpenAI/Anthropic-compatible proxy that uses `trigger.strip_take` to hide your take from the model, so the AI can't simply agree with you. It covers any model and any app that lets you set a base URL.
- **Better trigger:** replace the keyword heuristic with a cheap classifier call once it misfires.
- **Other-side run:** run the agent twice with opposite priors and show the gap (counters hidden steering).
