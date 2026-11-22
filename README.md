# Sententia

Sententia asks for your own view before an AI answers a judgement call, then keeps a record of whether the AI agreed, whether you changed your mind, and who turned out to be right.

Warnings and checks that come after an AI has answered barely change what people choose. In a 2026 Behavioural Insights Team trial, an AI recommending an unsuitable fund took the share of people choosing it from 21% to 47%, and an "are you sure?" screen made little difference. Disclosing the AI's conflict of interest did not help either, and expert analysts followed an agent's planted lean 86% of the time without noticing. By the time people see the answer they are anchored on it, so the gate gets their own judgement down first. The studies and the reasoning behind each part of the tool are in [RESEARCH.md](RESEARCH.md). The larger product this is heading towards, a way for organisations to measure whether human oversight of AI is real, is set out in [DIRECTION.md](DIRECTION.md).

## How it works

When a prompt looks like a judgement call, such as a decision, a recommendation or a choice between options, the gate first asks whether it needs deciding now and whether the AI adds anything you couldn't work out yourself. If it does, you write one line saying what you would do and why, and you can add how sure you are. A take that is too short, or that hands the decision back with "not sure" or "you decide", is sent back once with a nudge to commit to a best guess.

The AI then answers independently, says whether it agrees, gives the strongest case for the other option and says where it is most likely to be wrong. After reading the answer you can record whether you kept your view, moved partway towards the AI's or switched to it, and once the outcome is known you record who was right. The report shows how often the AI agrees with you, how often you switch when it doesn't, who wins those disagreements, and whether your confidence matches how often you are right. It also gives a calibration score, the Brier score, and says when a figure rests on too few decisions to read much into, since a good decision can still turn out badly.

The gate adjusts to your record. If you often switch to the AI when it disagrees, or your confidence doesn't match how often you turn out right, it asks you to say how sure you are with every take. Once you have a long, well-calibrated record it steps back and asks for a view at most once a day.

Many judgements don't look like decisions, such as asking for help with the phrasing of a report that quotes statistics. When a prompt says the work is about to be sent, published, submitted or posted, or includes `!review`, the gate asks what a critical reader would attack. You write that down with `attack:`, and the AI is then asked to read the work as a critic would rather than help you finish it.

If you don't know enough to judge yet, `!learn` asks the AI to explain the basics, point to sources and test you before it gives any view. `!skip` goes straight through, `!wrong` says it wasn't a judgement call, and `sen off` turns the gate off everywhere until you turn it back on.

Personal, business and money decisions are gated, for example "should I…", "is it worth…", "X or keep Y" and "which offer…". Coding and tooling prompts are left alone unless you add a take yourself, and follow-ups in a conversation that already has a take are not gated again. The rules live in `sententia/trigger.py` and are checked against the labelled prompts in `tests/test_trigger.py`, so a prompt that gets gated wrongly should be added there.

<p>
  <img src="https://raw.githubusercontent.com/Joe-Speed/sententia/main/docs/screenshots/panel.png" alt="The browser panel asking for your view before the message is sent" width="49%">
  <img src="https://raw.githubusercontent.com/Joe-Speed/sententia/main/docs/screenshots/terminal-home.png" alt="The sen home screen showing how often you wrote your view first" width="49%">
</p>

## Where it runs

| Part | What it does |
|---|---|
| Browser extension (`extension/`) | Works on chatgpt.com and claude.ai. It holds a judgement-call message until you write your view in a panel, or choose to learn the basics first, keeps that view in your browser so the AI never sees it, and asks afterwards whether the AI agreed and whether you kept your view. Work about to go out gets the critical-read panel instead. The toolbar button shows your record and lets you record outcomes. |
| Proxy (`sententia-proxy`) | Sits between any app and an OpenAI or Anthropic-format API. It strips your take or expected objection before the model sees it, has a judge model check whether the answer agreed, and shows your take and the verdict under the answer. |
| Claude Code hook (`sententia-hook`) | Blocks a judgement-call prompt until you add a take. Claude Code shows the agent the whole prompt, so the agent can see your take here, which the sycophancy research suggests is the weaker setup. If an independent judge is set up, the hook sends each answer to it when Claude finishes. |
| MCP server (`sententia-mcp`) | Gives any MCP client tools to commit a take, record the answer and final choice, and resolve outcomes. The model chooses whether to follow it. |

```
sententia/
  trigger.py      is this a judgement call, and is the take a real one
  ledger.py       decision lifecycle (commit, AI answer, final choice, outcome) and stats
  store.py        append-only JSONL log and the on/off switch
  prompts.py      all user- and model-facing text, shared by every adapter
  judge.py        independent judge on any OpenAI-compatible endpoint
  drill.py        error drills with planted AI mistakes
  team.py         counts-only summaries and the combined team view
  report.py       static HTML reports, personal and team
  cli.py          the sen command
  adapters/       claude_code.py, mcp.py and proxy.py
extension/        browser extension in TypeScript, with src/rules.ts generated from trigger.py and ledger.py
drills/           example drill cases on reporting statistics
```

## Install

```sh
uv tool install "~/Code-Projects/sententia[mcp]"   # puts sen, sententia-hook, -mcp and -proxy on your PATH
```

**Browser extension.** Build it once with `cd extension && npm ci && npm run build` (this needs Node). Then open `chrome://extensions`, turn on Developer mode, choose "Load unpacked" and pick the `extension` folder. To bring decisions made in the browser into the terminal, download the log from the extension's settings and run `sen import ~/Downloads/sententia-log.jsonl`. The extension can import a log the same way.

**Claude Code hook.** `sen install` adds the hook, which gates prompts, lists decisions waiting for an outcome when a session starts and sends answers to the independent judge, to `~/.claude/settings.json`, and `sen install --project` adds it to `.claude/settings.json` in the current folder only. Either way the previous file is kept as `settings.json.bak`.

**MCP.** `claude mcp add sententia -- sententia-mcp`, or point another client's MCP config at the `sententia-mcp` command.

**Proxy.**
```sh
SENTENTIA_UPSTREAM=https://api.openai.com sententia-proxy   # or https://api.anthropic.com, https://openrouter.ai/api, http://localhost:11434
```
Set the app's base URL to `http://127.0.0.1:8787/v1` for OpenAI-format clients, or `http://127.0.0.1:8787` for Anthropic-format ones, and keep your API key as normal. Setting `SENTENTIA_JUDGE_MODEL` alone has a separate, cheaper model on the same provider judge agreement, so the answering model isn't marking its own work. With `!other` in the prompt, or `SENTENTIA_OTHER_SIDE=1`, the proxy also runs an independent answer that assumes the obvious answer is wrong and shows it underneath. Gated answers are fetched in full so they can be judged, which means a streaming app receives them all at once rather than word by word.

**Independent judge.** For a judge from a different provider, used by both the proxy and the Claude Code hook, point these at any OpenAI-compatible endpoint. A small, fast model is enough, since it only answers yes or no. Every recorded verdict notes whether it came from the judge, from you, or from the answering model itself, and the report marks the last kind.
```sh
export SENTENTIA_JUDGE_URL=https://generativelanguage.googleapis.com/v1beta/openai
export SENTENTIA_JUDGE_KEY=...      # that provider's API key
export SENTENTIA_JUDGE_MODEL=gemini-2.5-flash
```

## Writing a take

```
should I accept the startup's offer or stay where I am?
take: stay, because the startup only has six months of runway (70%)
```

In Claude Code you don't need to resend the question. When the gate holds it back, reply with just the `take:` line and Claude answers the original question. The confidence in brackets is optional unless your record has made the gate firmer. In the browser extension you write the view in the panel instead. Enter saves it, Shift+Enter starts a new line, the number keys pick how sure you are, and Esc goes back to your message. For work about to go out, add the objection you expect:

```
!review here is my piece on clinic wait times, can you tidy the introduction
attack: forty patients is too small a sample to say waits have improved
```

## Your record

```sh
sen                                # your record, with outcomes to record if you want
sen stats                          # your record in the terminal
sen report                         # the same as an HTML page
sen list                           # every decision
sen final <id> kept|partway|switched  # after reading the answer
sen resolve <id> me|ai|both|neither  # once you know the outcome
sen import ~/Downloads/sententia-log.jsonl  # add the browser's record to this one
sen delete <id>                    # remove one decision
sen clear                          # delete your whole record
sen drill drills/statistics.json   # practise spotting planted mistakes
sen off                            # or on
sen uninstall                      # remove the Claude Code hooks
sen help                           # every command
sen version
```

In a drill you answer each question yourself first, then read an AI answer and say whether something is wrong with it. Some answers contain a planted mistake, and the share you catch is the most direct measure of whether you are checking the AI or approving it. A drills file is a JSON list of cases with `id`, `question`, `ai_answer`, `flawed` and `explanation`, and an organisation can write its own from real cases in its field.

## Team view

Each person runs `sen summary me.json` and shares the file. It holds monthly counts only, such as how many decisions, agreements, switches, skips and drill cases there were, with no takes, questions, answers or ids. Whoever compiles the report runs `sen team *.json`, which refuses to combine fewer than five people so no one's figures can be picked out. The team report shows the catch rate on planted mistakes, false alarms, how often people switch to the AI or move partway, how often the gate is skipped, how many verdicts were checked independently, and calibration, month by month, with a note on how the figures relate to Article 14 of the EU AI Act. Nothing is sent anywhere, so collecting the files is up to the team. In the browser extension, "Download team summary" under Settings and your data makes the same file, and "Practise spotting the AI's mistakes" runs the statistics drill or your own drills file.

The log is kept at `~/.sententia/log.jsonl`, or wherever `SENTENTIA_LOG` points. Decisions more than a week old without an outcome are listed under the next gate message or answer until you record one.

## Tests

```sh
pytest -q                              # Python core, adapters, and parity with the extension (needs the mcp extra and Node 22.18 or later)
ruff check .
cd extension && npm ci && npm test     # type-checks, builds, and runs the extension against a simulated chat page
cd extension && npm run package       # zips for the Chrome Web Store (also Edge) and Firefox, in extension/dist
```

The website, a home page with the install steps and this writing as pages, is built into `web/_site` with `python3 -m web.build`, and published to GitHub Pages on every push to main.

To remake the screenshots in `docs/screenshots` from a made-up record, build the extension and run `python3 docs/screenshots/make.py` (it needs `pyte`, `pillow` and Chrome).

After changing `trigger.py`, run `python3 -m tests.test_extension --write` to regenerate `extension/src/rules.ts`, since a test fails while the two disagree.

## Not done yet

The extension's selectors for ChatGPT and Claude have only been tested against a simulated page, so they may need adjusting when either site changes its markup. The trigger is still a keyword heuristic and could be replaced by a small classifier if it misfires often. The team view works from shared files rather than a hosted service. There is no PyPI or extension store release yet, and no evidence yet that the gate improves decisions. The trial that would test it is described in [DIRECTION.md](DIRECTION.md).

## Contributing

Sententia is open source, and issues and pull requests are welcome. [CONTRIBUTING.md](CONTRIBUTING.md) explains how to set it up, what the tests check and how changes are reviewed. Everyone taking part is expected to follow the [code of conduct](CODE_OF_CONDUCT.md).

## Privacy and security

What is stored and where is set out in [PRIVACY.md](PRIVACY.md). To report a security problem, see [SECURITY.md](SECURITY.md).

## Licence

Apache License 2.0. See [LICENSE](LICENSE).
