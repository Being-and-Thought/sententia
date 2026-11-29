

## Platform

Website

## Users

Sententia will predominantly aim at three groups of users, however this is not an exhaustive list: people who use AI every day and want to keep their own judgements; organisations weighing it as evidence of human oversight, such as compliance, risk and training teams; and researchers.

## Product Purpose

Sententia asks for a person's own view before an AI answers a judgement call, then records whether the AI agreed, whether the person kept their view, moved partway or switched. It measures whether people use their own judgement, never whether the outcome itself turned out to be right. Success for an individual is knowing whether they judge the AI's advice or only approve it. Success for an organisation is evidence that its people check the AI instead of only approving it.

## Positioning

The view is written down before the answer is seen, and the model is kept from seeing it. Checks shown after an answer do not have much effect (BIT 2026) and therefore Sententia creates the check before the formal decision/judgement is made. 

## Operating Context

Sententia runs as a browser extension on chatgpt.com and claude.ai, a Claude Code hook, an OpenAI/Anthropic-format API proxy, and an MCP server. It records live in a local JSONL log. Error drills with planted mistakes and a counts-only team summary (groups of five or more) exist in first form. There is currently no hosted service involved.

## Capabilities and Constraints

Sententia is an open source project, under the Apache 2.0 license. All data stays on the user's machine. There is no server, accounts or analytics. As of now, there is no evidence yet that the gate improves decisions and trials to test this have yet to be run.

## Brand Commitments

Sententia is a Being and Thought project (github.com/Being-and-Thought) and its website is styled as such. The name Sententia is Latin for a judgement a person is prepared to stand behind and the command used in terminal is `sen`. The voice aims for plain, complete sentences and British spelling.

## Evidence on Hand

The RESEARCH.md which includes academic studies with sources, is both the motivation and reasoning behind Sententia, as well as the main body of supporting evidence for how the tool currently works. This is likely subject to change as formal tests and user interactions are recorded. See DIRECTION.md which documents regulation and a trial plan, for more details.

## Product Principles

- Your judgement comes first, before the answer is seen.
- Keep the record honest, including about luck and small samples.
- Nothing leaves the person's machine unless they choose to send it.
- Claim only what the evidence supports.
