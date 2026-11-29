# Changelog

## 0.6.3

- Sententia is described in one plain sentence everywhere, and the browser extension and the website have the S logo.
- A message with a very long run of blank lines or spaces no longer takes minutes to check, which could hold up the API proxy.

## 0.6.2

- The package lists its author, licence, supported Python versions and keywords on PyPI, and the repository has a citation file.

## 0.6.1

- `sen drill` on its own runs the statistics drill, which is now included in the package, so it works after `pip install`.
- The README's links and the package's links work on PyPI.
- The browser extension is not published in the extension stores; contributors can do so from the release zips.

## 0.6.0

- Outcomes are gone. Sententia no longer asks or records who turned out right, and the reports have no calibration or Brier score; the record is about whether you used your own judgement. `sen resolve` and the MCP tool `resolve_decision` are removed, `calibration_stats` is now `record_stats`, and older logs with outcomes still load.
- The gate now asks for how sure you are when you often switch to the AI or often skip it, and steps back to once a day after a long record of writing your view first and mostly standing by it.
- `sen` and the extension's popup ask what you did after an answer (kept, partway or switched) instead of who was right.
- The website has a new design, and the docs have been rewritten to be shorter and plainer.
- Error drills in the browser extension, from the popup's "Practise spotting the AI's mistakes", with the statistics drill built in or your own drills file.
- "Download team summary" in the extension makes the same counts-only file as `sen summary`, so browser users can join a team report.
- The website is published to GitHub Pages, and the screenshots now show on the guide page.
- CONTRIBUTING.md and a code of conduct.
- The proxy refuses requests from web pages on other sites, so a page open in your browser can't use it.
- Your log, reports and held question are saved so that only your user account can read them.
- Decisions where the AI agreed no longer wait for you to say what you did, and removing a decision in the popup takes a second click.
- A decision whose view was trimmed from an old log is no longer counted, the same as in the extension.
- Team summaries carry a random id, so a team report counts each person once even if they send a newer summary.
- `sen install` no longer fails on the first keypress in an interactive terminal.
- In the browser, a judgement call in a different chat is asked about even soon after a view in another one, and a quick double click in a drill no longer counts a case twice.
- `sen team` refuses summaries with counts that cannot fit together, and drill and summary files have a size limit.

- `sen import` and the extension's "Import a log" bring the browser and terminal records together.
- `sen delete`, `sen clear`, and "Remove" and "Delete all data" in the extension.
- "Not a judgement call" in the panel, `wrong` in Claude Code and `!wrong` in the proxy, counted separately from skips.
- Turn the extension on or off for each site.
- `sen version`, arrow keys in the interactive screens on Windows, and a size limit on the terminal log.
- A welcome page when the extension is installed, and a clear message wherever your record would be before there is one.
- In the panel, Tab stays inside it and closing it returns you to the message box.

## 0.5.0

- Renamed to Sententia, with `sen` as the command.
- Leads with whether you wrote your own view first and kept it when the AI disagreed. Recording outcomes is optional and nothing asks for them.
- Browser extension rewritten in TypeScript, with builds for Chrome, Edge and Firefox.
- Interactive setup with `sen install`, a home screen with `sen`, and `sen uninstall`.
- One-word replies when Claude Code holds a question: skip, learn, help and off.
