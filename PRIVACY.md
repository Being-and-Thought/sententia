# Privacy

Sententia keeps everything on your own computer. It has no server, no accounts and no analytics, and nothing is ever sent to the people who make it.

## What is stored

| Where | What |
|---|---|
| Browser extension | In the browser's own extension storage: the first 500 characters of each question it held, the view you wrote, how sure you were, whether the AI agreed, whether you kept your view, the outcome if you recorded one, and a count of skips. Nothing about a skipped question is kept. |
| Terminal and Claude Code | In `~/.sententia/log.jsonl`: the same fields, plus the first 1,000 characters of the AI's answer. A question the gate is holding is kept in `~/.sententia/held.json` for 30 minutes. `sen report` writes `~/.sententia/report.html`. |
| Claude Code settings | `sen install` adds the hook to `~/.claude/settings.json` and keeps your previous file as `settings.json.bak`. |

## What is sent anywhere

- The browser extension makes no network requests. Your view is never added to your message. If you choose "Learn the basics first" or ask for a critical read, a fixed request is added to your message, which you can see before the AI answers.
- In Claude Code, your take is part of the prompt you send, so Claude sees it.
- The API proxy and the independent judge only run if you set them up, and they only talk to the AI service you configure.

## Removing your data

- Browser: "Delete all data" in the extension's settings, or uninstall the extension, which deletes its storage.
- Terminal: `sen clear` deletes your record and the reports made from it, and `sen uninstall` removes the hook.
- One decision: `sen delete <id>`, or "Remove" next to it in the extension.
