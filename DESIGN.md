---
name: Sententia
description: A soft, rounded base with a scholar's margin; your view written first, the AI's answer opened second.
colors:
  ground: "#fbf7e9"
  card: "#fffdf4"
  ink: "#1d1c19"
  ink-2: "#5b584f"
  line: "#1d1c194d"
  rule: "#1d1c1926"
  hero: "#0e3b44"
  hero-ink: "#fbf7e9"
  shadow: "#1d1c19"
  teal: "#0e3b44"
  teal-bg: "#d7ebe9"
  coral: "#8a2e1c"
  coral-bg: "#ffe1d8"
  mint: "#1f5133"
  mint-bg: "#d9f0dd"
  lilac: "#3f2f7a"
  lilac-bg: "#e8e0ff"
  rubric: "#8a2e1c"
typography:
  display:
    fontFamily: "Fraunces, Georgia, serif"
    fontSize: "clamp(40px, 8vw, 64px)"
    fontWeight: 400
    lineHeight: 1.02
    letterSpacing: "-0.02em"
  heading:
    fontFamily: "Fraunces, Georgia, serif"
    fontSize: "clamp(26px, 5vw, 36px)"
    fontWeight: 400
    lineHeight: 1.1
  locus:
    fontFamily: "Fraunces, Georgia, serif"
    fontSize: "19px"
    fontWeight: 400
    lineHeight: 1.3
  body:
    fontFamily: "Manrope, system-ui, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.6
  label:
    fontFamily: "JetBrains Mono, ui-monospace, monospace"
    fontSize: "12px"
    letterSpacing: "0.12em"
rounded:
  tag: "8px"
  code: "16px"
  card: "24px"
  section: "40px"
  pill: "999px"
spacing:
  page-max: "820px"
  margin: "168px"
  gutter: "32px"
---

# Design system: Sententia

## Overview

The site, the personal report and the browser extension share one look: a cream ground, rounded cream cards with soft 2px borders, Fraunces for headings and Manrope for text. The dark teal panel with a hard offset shadow marks the one thing that matters most on a page (on the site, the example entry; in the report, "You thought first").

The website adds a reading layer taken from the commonplace book: on long pages, section headings hang in rubric red in a left margin beside a thin red ruled line, and the page ground carries a faint laid-paper texture. The red is the palette's coral, so the accent belongs to the same system.

The tokens live in `sententia/report.py` (`CSS`), which the site imports. The site's own layer is `web/site.css`. Dark mode comes from the report's `prefers-color-scheme` tokens.

## Colors

Cream ground and card, near-black ink, and a muted second ink for notes. Teal is the main accent and the hero panel. Coral, mint and lilac are status colours (disagreed, kept, moved partway) and each has a pale background for tags. On the site, coral doubles as the rubric: margin headings, the ruled margin line, the small label above the title and the short rule under home section headings. Use it for nothing else.

## Typography

Fraunces at display and heading sizes, and at 19px for margin headings. Manrope for all running text and controls. JetBrains Mono only for small tracked labels, dates and code.

## Layout

One column, 820px at most. Reading pages put the whole document in one card. Above 760px the card has a 168px margin and a 32px gutter: headings hang there, right-aligned, and tables, the contents list and table section headings span the full card width. Below 760px the margin folds away and headings sit in the text.

## Elevation & Depth

No soft shadows. The hero panel and hover states on cards and page-turn buttons use a hard offset shadow in ink (4–6px, no blur). This is deliberate, part of the look the owner chose.

## Shapes

Sections 40px (28px on phones), cards 24px, code blocks 16px, tags 8px, buttons and page turns fully rounded.

## Components

- Running head: Fraunces wordmark left, page links right, current page underlined.
- Prose card: the document, with a contents list (two columns, its own rounded panel) on pages with five or more sections, and rounded previous/next buttons below.
- Hero panel: teal, holding the example entry. "Your view, written first" sits in a cream box; "Open the AI's answer" is a pill that reveals the answer in outlined boxes with one short fade.
- Cards: mono label, Fraunces title, muted text. Never nested inside another card.
- Steps: lilac numbered circles.
- Tags and tiles: as in the report.

## Do's and Don'ts

- Do keep cards one level deep.
- Do keep rubric red to the margin and the few accents listed above.
- Don't add soft or coloured glow shadows; depth is the hard ink offset or nothing.
- Don't load fonts from a third party on the site; they are served from `web/fonts`.
- Known gap: the extension panel (`extension/panel.css`) uses the palette but not the rubric layer.
