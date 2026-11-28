# Where Sententia is going

Sententia began as a personal tool for people who use AI every day and want to keep thinking for themselves. It reaches the people who need it least. Those willing to install a hook or a proxy already care about forming their own view, and Buçinca and colleagues found they are also the ones who gain most from friction. The people in the Behavioural Insights Team and Bayreuth studies, who moved their savings into an unsuitable fund because an AI suggested it, will never install a developer tool.

## The larger problem

An organisation that puts a person in front of an AI's recommendation and calls it human oversight usually cannot tell whether that person is judging the recommendation or approving it. A high agreement rate fits both a very good AI and a reviewer who has stopped checking.

Sententia already records what would tell the two apart: whether a person wrote their own view before seeing the AI's answer or skipped that step, how often the AI agreed with them, and whether they kept their view, moved partway or switched when it did not. Gathered across a team, those records show whether people are still using their own judgement or have handed it to the AI. That measure is the larger product.

## Why organisations will need it

Article 14 of the EU AI Act requires high-risk AI systems to be built so that the people overseeing them can stay aware of the tendency to over-rely on the system's output, and it names automation bias. High-risk uses include credit scoring, recruitment, education and access to essential services. The Digital Omnibus (Regulation (EU) 2026/1744) moved the deadline for these systems from August 2026 to 2 December 2027, and to August 2028 for AI built into regulated products such as medical devices. In the UK, the FCA published guidance in October 2026 on good and poor practice with AI in financial services, which keeps firms responsible for customer outcomes under the Consumer Duty, and the Mills Review raised concerns about AI giving advice-like financial guidance.

A firm that can show its staff form a view before the AI answers, and how often they catch the AI's mistakes, has evidence to put before a regulator. Approval logs cannot provide it. The only way to tell a good AI from an unchecked one is to measure how often people catch errors known to be there, which is why error drills are part of the design.

A search in November 2026 found academic proposals for measuring oversight, such as an Oversight Quality Index built on override rate, catch rate and calibration, and plenty of consultancy guidance, but no product that measures it this way. That should be checked properly before any pitch.

## Who it is for

Individuals come first, through the tools that exist now. They are less the end product than the way evidence is gathered and the way people first meet the idea.

Organisations where a person signs off on an AI's recommendation are the main product: financial advice and lending, clinical decision support, hiring, legal review and insurance claims. The decisions matter there, and regulation is asking them to show that oversight works.

Education is the third. The evidence from Bastani and colleagues and from Shen and Tamkin makes answering first, and learning before asking, a natural fit for AI tutors, and schools and universities make good trial partners because the tasks have right answers.

## The design, and what exists of it

Each part below exists in a first form, with no hosted service behind it.

### Error drills

An organisation mixes cases with known, planted AI mistakes into practice sessions, much as phishing simulations test whether staff spot a fake email. The share caught is the most direct measure of oversight there is. Drills run on practice cases, never on live decisions, and staff are told they exist even if they are not told which cases they are. `sen drill` and the browser extension both run them, and an example set on reporting statistics is in `drills/`.

### A team report

The team view shows agreement rate, switch rate after disagreeing, catch rate on drills and how often the gate is skipped, month by month, since engagement tends to fade. It is written to be handed to a compliance team or a regulator, explains its method in plain language, and maps each figure to the requirement it supports. `sen summary` exports monthly counts with no text or ids, and `sen team` combines them into a report.

### Privacy in the team view

If people believe their takes are being watched, they will write safe ones or skip the gate, and the measure stops meaning anything. So takes stay on the person's own machine, the organisation sees only figures for groups of five or more, and anything more detailed needs the person's consent. This also keeps the tool on the right side of data protection law.

### Takes the model cannot see

A model that can see the user's view leans towards it, and leans further the more certain the user sounds. For organisations the gate sits between staff and the model, as the proxy and extension already do, so the model never sees the take. The Claude Code hook, where it can, stays as the lightweight personal option.

### A gate that adapts

Buçinca and colleagues (2026) found that support adapted to each person's skill beat a fixed approach. The gate asks for confidence with every take when someone's record shows they often switch to the AI or skip the gate, and steps back to once a day for a long record of writing their view first and mostly standing by it.

### Moving partway

Research on advice shows that averaging two views often beats choosing either, so besides keeping a view or switching, a person can record that they moved partway. It is a more honest record and matches how the advice literature measures influence.

### A check before work goes out

Many judgements sit inside ordinary requests, such as tidying a report that quotes statistics, and a gate that fires only on decisions misses them. With `!review`, or when someone says they are about to send, publish or submit something, the gate asks what a critical reader would attack, then has the model read the work as that reader would. In the proxy and the extension the model never sees the person's answer.

### An independent judge

Any figure put before a regulator has to come from a judge independent of the model being judged, ideally from a different provider. The judge works with any OpenAI-compatible endpoint and is used by the proxy and by a Claude Code hook that runs when Claude finishes. Every verdict records who made it, and the report marks the ones the answering model made about itself.

### Judgement, not results

The record measures whether people used their own judgement, not whether it turned out right. A sound decision can go badly through luck and a careless one can go well, so scoring people on outcomes would reward the wrong thing and push them to defer whenever the AI seems more likely to be right. What matters for oversight is that a person formed a view, weighed the AI's answer against it, and decided for themselves.

## What has to be true first

None of this has evidence yet. The biggest risk is that people will not put up with the friction: the reflective arm of BIT's study lost a third of its participants. So the order of work follows the evidence.

First, a trial with one partner, ideally a finance or advice team or a university course. It would compare people working with and without the gate and measure how often they catch planted errors, how often they hold to their own view when the AI pushes back, how many are still using it after a few weeks, and how long decisions take. The Behavioural Insights Team would be a natural collaborator, since the trial tests the timing their own report recommends, and a good result would be publishable.

Second, the team view, drills, independent judge and privacy rules, built as what the trial needs rather than as a finished product. First forms of each now exist.

Third, if the trial shows the gate works and people keep using it, a hosted version: accounts and consent, a gateway in front of the organisation's AI provider, the oversight report, and the security and data protection work a regulated customer will ask for.

## Sources

- EU AI Act, Article 14 on human oversight, and the Digital Omnibus deadlines: [Gibson Dunn](https://www.gibsondunn.com/eu-ai-act-omnibus-agreement-postponed-high-risk-deadlines-and-other-key-changes/), [Cooley](https://cdp.cooley.com/digital-ai-omnibus-delays-key-deadlines-introduces-new-rules/), and on automation bias in the Act, [arXiv 2502.10036](https://arxiv.org/abs/2502.10036)
- FCA guidance on AI in financial services (October 2026) and the Mills Review: [Latham and Watkins](https://www.lw.com/en/insights/fca-issues-guidance-for-firms-on-their-use-of-ai), [Freeths](https://www.freeths.co.uk/insights-events/legal-articles/2026/fca-s-mills-review-agentic-ai-consumer-duty-and-the-future-of-financial-services/)
- Measuring oversight and the limits of approval logs: [Oversight Quality Index preprint](https://www.alphaxiv.org/abs/2609.measuring-oversight-ai-decision-systems), [DLA Piper](https://www.dlapiper.com/en/insights/publications/law-in-tech/2026/human-oversight-in-automated-decision-making)
- The studies behind the design are in [RESEARCH.md](RESEARCH.md).

The regulatory summaries come from law-firm write-ups, not the primary texts, so check the wording against the regulation and the FCA's own pages before quoting it.
