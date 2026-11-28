# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Three readers, all confirmed: people who use AI every day and want to keep their own judgement (they read why, then install); organisations weighing it as evidence of human oversight, such as compliance, risk and training teams facing Article 14 of the EU AI Act or the FCA's Consumer Duty; and researchers who come for the evidence and the proposed trial and may collaborate.

## Product Purpose

Sententia asks for a person's own view before an AI answers a judgement call, then records whether the AI agreed, whether the person kept their view, moved partway or switched. It measures whether people use their own judgement, never whether it turned out right. Success for an individual is knowing whether they judge the AI's advice or only approve it. Success for an organisation is evidence that its people check the AI instead of only approving it.

## Positioning

The view is written down before the answer is seen, and the model is kept from seeing it. Checks shown after an answer barely work (BIT 2026); getting the judgement down first is the mechanism no "are you sure?" screen can copy.

## Operating Context

Runs as a browser extension on chatgpt.com and claude.ai, a Claude Code hook, an OpenAI/Anthropic-format API proxy, and an MCP server. Records live in a local JSONL log. Error drills with planted mistakes and a counts-only team summary (groups of five or more) exist in first form. No hosted service.

## Capabilities and Constraints

Open source, Apache 2.0. Everything stays on the user's machine; no server, accounts or analytics. Not yet released on PyPI or extension stores. There is no evidence yet that the gate improves decisions; the trial is still to be run.

## Brand Commitments

Sententia is a Being and Thought project (github.com/Being-and-Thought); its website is styled like beingandthought.com. Name: Sententia, Latin for a judgement a person is prepared to stand behind; the command is `sen`. Voice: plain, complete sentences, British spelling, no hype and no jargon; thoughtful without sounding philosophical.

## Evidence on Hand

RESEARCH.md (studies with sources), DIRECTION.md (regulation and trial plan), screenshots in docs/screenshots. No users, customers, testimonials or results exist; never invent them.

## Product Principles

- Your judgement comes first, before the answer is seen.
- Keep the record honest, including about luck and small samples.
- Nothing leaves the person's machine unless they choose to send it.
- Claim only what the evidence supports.
