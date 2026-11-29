# Privacy

Sententia stores everything on your own computer. It has no server, no accounts and no analytics, and sends nothing to its developers.

## What is stored

- Browser extension: in the browser's extension storage, the first 500 characters of each question it held, the view you wrote, how sure you were, whether the AI agreed, what you did afterwards, and a count of skipped questions.
- Terminal and Claude Code: the same fields in `~/.sententia/log.jsonl`, plus the first 1,000 characters of the AI's answer.

## What is sent

- The browser extension makes no network requests, and your view is not added to your message.
- In Claude Code your view is part of the prompt you send, so the model sees it.
- The API proxy and the independent judge run only if you configure them, and contact only the AI service you specify.
- A team summary, which you make and send yourself, holds monthly counts and a random id. The id is made once for your record and says nothing about you; it lets a team report count you once if you send a newer summary later. The person who combines the summaries can read each one, so send yours only to someone you trust with your counts.

## Deleting your data

Run `sen clear` in the terminal, choose "Delete all data" in the extension's settings, or uninstall the extension. `sen delete <id>` removes a single decision.
