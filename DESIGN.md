---
name: Sententia
description: A Being and Thought project, styled like beingandthought.com.
colors:
  dark-bg: "#000000"
  dark-panel: "#0f0f0f"
  dark-ink: "#f5f5f5"
  dark-text: "#e5e5e5"
  dark-muted: "#a8a8a8"
  light-bg: "#ffffff"
  light-panel: "#f6f6f6"
  light-ink: "#0a0a0a"
  light-text: "#1f1f1f"
  light-muted: "#4a4a4a"
  light-accent: "#192231"
typography:
  display:
    fontFamily: "Georgia, Libre Baskerville, serif"
    fontSize: "clamp(34px, 6vw, 48px)"
    fontWeight: 400
    lineHeight: 1.12
  body:
    fontFamily: "Georgia, Libre Baskerville, serif"
    fontSize: "17px"
    lineHeight: 1.7
  ui:
    fontFamily: "-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"
    fontSize: "14px"
rounded:
  code: "8px"
  panel: "10px"
  pill: "999px"
spacing:
  page-max: "720px"
---

# Design system: Sententia

## Overview

Sententia is a Being and Thought project, and its website (`web/`) follows beingandthought.com: Georgia throughout, monochrome, hairline rules, plenty of space. It follows the reader's system setting: white ink on black in dark mode, near-black on white with a navy accent in light mode. The stylesheet is `web/site.css`; the page shell is `web/build.py`.

## Colors

Black and white only, with greys for secondary text and hairlines. Navy (#192231) is the light-mode accent. No other colour.

## Typography

Georgia for headings and reading text. The system sans for small interface text: navigation, labels, captions, the contents list and page turns. System monospace for code.

## Layout

One 720px column. A running head with a hairline beneath it, then the page, then previous and next links and a short footer crediting Being and Thought.

## Components

- Example entry on the home page: a panel with the question, "Your view, written first", and an "Open the AI's answer" pill that reveals the answer with a short fade.
- Contents list on pages with five or more sections, between hairlines.
- Code in a panel with a hairline border and 8px corners.

## Known divergence

The personal report (`sententia/report.py`) and the browser extension still use the earlier cream and teal look.
