# Sententia

*Sententia* is Latin for a judgement: a view someone has formed and is prepared to stand behind. This tool asks for yours before an AI answers a judgement call, then keeps a record of whether the AI agreed and whether you held to your view, moved partway or gave it up.

Once you have read an AI's answer, it is hard to know what you would have thought without it. In a 2026 Behavioural Insights Team trial, an AI recommending an unsuitable fund raised the share of people choosing it from 21% to 47%, and an "are you sure?" screen shown afterwards made little difference. Telling people the AI had a conflict of interest did not help either, and expert analysts matched an agent's planted lean 86% of the time without suspecting it. Writing your own view down first leaves you something to set the answer against.

The studies, and how each part of the tool follows from them, are in [RESEARCH.md](RESEARCH.md). [DIRECTION.md](DIRECTION.md) describes where the project is going: a way for organisations to show that the people overseeing an AI are checking its advice and not only approving it.

## How it works

When a prompt looks like a judgement call, such as a decision, a recommendation or a choice between options, the gate first asks whether it needs deciding now and whether the AI adds anything you could not work out yourself. If it does, you write one line saying what you would do and why, and you can add how sure you are. A take that is too short, or that hands the decision back with "not sure" or "you decide", is returned once with a request for your best guess.

The AI then answers on its own terms. It says whether it agrees, makes the strongest case for the other option and says where it is most likely to be wrong. After reading it you note whether you kept your view, moved partway or switched to the AI's. The record shows whether you are using your own judgement: how often you wrote your view first instead of skipping, how often the AI agreed with you, and what you did when it did not. It does not score whether your view turned out right, since a sound judgement can still go badly.

The gate adjusts to your record. If you often switch when the AI disagrees, or often skip the gate, it asks how sure you are with every take. Once you have a long record of writing your view first and mostly standing by it, it steps back and asks at most once a day.

Some judgements do not look like decisions, such as asking for help phrasing a report that quotes statistics. When a prompt says the work is about to be sent, published, submitted or posted, or includes `!review`, the gate asks what a critical reader would attack. You write that down after `attack:`, and the AI reads the work as that critic would instead of helping you finish it.

If you do not yet know enough to judge, `!learn` asks the AI to explain the basics, point to sources and test you before it gives a view. `!skip` goes straight through, `!wrong` marks a prompt that was not a judgement call, and `sen off` turns the gate off everywhere until you turn it back on.

Personal, business and money decisions are gated: "should I…", "is it worth…", "X or keep Y", "which offer…". Coding and tooling prompts are left alone unless you add a take yourself, and a conversation that already has a take is not gated again. The rules are in `sententia/trigger.py` and are tested against the labelled prompts in `tests/test_trigger.py`, so a prompt that is gated wrongly belongs there.

<p>
  <img src="https://raw.githubusercontent.com/Joe-Speed/sententia/main/docs/screenshots/panel.png" alt="The browser panel asking for your view before the message is sent" width="49%">
  <img src="https://raw.githubusercontent.com/Joe-Speed/sententia/main/docs/screenshots/terminal-home.png" alt="The sen home screen showing how often you wrote your view first" width="49%">
</p>

## Where it runs

| Part | What it does |
|---|---|
| Browser extension (`extension/`) | Works on chatgpt.com and claude.ai. It holds a judgement-call message until you write your view in a panel or choose to learn the basics first. Your view stays in the browser, so the AI never sees it. Afterwards it asks whether the AI agreed and whether you kept your view. Work about to go out gets the critical-read panel instead, and the toolbar button shows your record. |
| Proxy (`sententia-proxy`) | Sits between any app and an OpenAI or Anthropic-format API. It removes your take or expected objection before the model sees it, has a judge model decide whether the answer agreed, and shows your take and the verdict under the answer. |
| Claude Code hook (`sententia-hook`) | Holds a judgement-call prompt until you add a take. Claude Code passes the whole prompt to the agent, so here the agent can see your take, which the sycophancy research suggests is the weaker setup. If an independent judge is configured, the hook sends each answer to it when Claude finishes. |
| MCP server (`sententia-mcp`) | Gives any MCP client tools to commit a take, record the answer and final choice, and read the record. Whether to use them is up to the model. |

```
sententia/
  trigger.py      is this a judgement call, and does the take commit to an answer
  ledger.py       decision lifecycle (commit, AI answer, final choice) and stats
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

It is not yet on PyPI, so install it from the source:

```sh
git clone https://github.com/Joe-Speed/sententia
pip install -e "./sententia[mcp]"   # puts sen, sententia-hook, -mcp and -proxy on your PATH
```

**Browser extension.** Build it once with `cd extension && npm ci && npm run build`, which needs Node. Then open `chrome://extensions`, turn on Developer mode, choose "Load unpacked" and pick the `extension` folder. To bring browser decisions into the terminal, download the log from the extension's settings and run `sen import ~/Downloads/sententia-log.jsonl`. The extension can import a log the same way.

**Claude Code hook.** `sen install` adds the hook to `~/.claude/settings.json`, and `sen install --project` adds it to `.claude/settings.json` in the current folder only. The previous file is kept as `settings.json.bak`. Besides gating prompts, the hook sends each answer to the independent judge when Claude finishes, if one is set up.

**MCP.** `claude mcp add sententia -- sententia-mcp`, or point another client's MCP config at the `sententia-mcp` command.

**Proxy.**
```sh
SENTENTIA_UPSTREAM=https://api.openai.com sententia-proxy   # or https://api.anthropic.com, https://openrouter.ai/api, http://localhost:11434
```
Set the app's base URL to `http://127.0.0.1:8787/v1` for OpenAI-format clients, or `http://127.0.0.1:8787` for Anthropic-format ones, and keep your API key as it is. Setting `SENTENTIA_JUDGE_MODEL` alone has a separate, cheaper model on the same provider judge agreement, so the answering model is not marking its own work. With `!other` in the prompt, or `SENTENTIA_OTHER_SIDE=1`, the proxy also runs a second answer that assumes the obvious answer is wrong and shows it underneath. Gated answers are fetched whole so they can be judged, so a streaming app receives them all at once.

**Independent judge.** For a judge from a different provider, used by both the proxy and the Claude Code hook, point these at any OpenAI-compatible endpoint. A small, fast model is enough. Every verdict records whether it came from the judge, from you or from the answering model, and the report marks the last kind.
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

In Claude Code you do not need to resend the question. When the gate holds it, reply with the `take:` line alone and Claude answers the original question. The confidence in brackets is optional unless your record has made the gate firmer. In the browser you write the view in the panel: Enter saves it, Shift+Enter starts a new line, the number keys set how sure you are, and Esc goes back to your message. For work about to go out, add the objection you expect:

```
!review here is my piece on clinic wait times, can you tidy the introduction
attack: forty patients is too small a sample to say waits have improved
```

## Your record

```sh
sen                                # your record, and answers to note what you did after
sen stats                          # your record in the terminal
sen report                         # the same as an HTML page
sen list                           # every decision
sen final <id> kept|partway|switched  # after reading the answer
sen import ~/Downloads/sententia-log.jsonl  # add the browser's record to this one
sen delete <id>                    # remove one decision
sen clear                          # delete your whole record
sen drill drills/statistics.json   # practise spotting planted mistakes
sen off                            # or on
sen uninstall                      # remove the Claude Code hooks
sen help                           # every command
sen version
```

In a drill you answer each question yourself, then read an AI answer and say whether something is wrong with it. Some answers contain a planted mistake. The share you catch is the most direct measure there is of whether you are checking the AI or approving it. A drills file is a JSON list of cases with `id`, `question`, `ai_answer`, `flawed` and `explanation`.

The log is kept at `~/.sententia/log.jsonl`, or wherever `SENTENTIA_LOG` points.

## Team view

Each person runs `sen summary me.json` and shares the file, which holds monthly counts only: decisions, agreements, switches, skips and drill cases, with no takes, questions, answers or ids. Whoever compiles the report runs `sen team *.json`. It refuses fewer than five people, so no one's figures can be picked out. The report shows, month by month, the catch rate on planted mistakes, false alarms, how often people switch or move partway, how often the gate is skipped, and how many verdicts were judged independently, with a note on how these relate to Article 14 of the EU AI Act. Nothing is sent anywhere; collecting the files is up to the team. In the browser extension, "Download team summary" under Settings makes the same file, and "Practise spotting the AI's mistakes" runs a drill.

## What is not done yet

The extension's selectors for ChatGPT and Claude have only been tested against a simulated page, so they may need adjusting when either site changes. The trigger is a keyword heuristic and could become a small classifier if it misfires often. The team view works from shared files, not a hosted service. There is no PyPI or extension store release. And there is no evidence yet that the gate improves decisions; the trial that would test it is described in [DIRECTION.md](DIRECTION.md).

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) and the [code of conduct](CODE_OF_CONDUCT.md).

## Privacy and security

What is stored, and where, is in [PRIVACY.md](PRIVACY.md). To report a security problem, see [SECURITY.md](SECURITY.md).

## Licence

Apache License 2.0. See [LICENSE](LICENSE).
