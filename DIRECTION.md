# Where Judgement Gate is going

Judgement Gate started as a personal tool for people who use AI every day and want to keep thinking for themselves. That version is useful, but it reaches the people who need it least. The people who already care about forming their own view are the ones who install a hook or a proxy, and they are also the ones Buçinca and colleagues found benefit most from friction. The people in the Behavioural Insights Team and Bayreuth studies, who moved their savings into an unsuitable fund because an AI suggested it, will never install a developer tool. This document sets out the larger product the evidence points to, how the design changes to get there, and what has to be true before each step is worth building.

## The larger problem

The research describes a structural problem rather than a personal one. People are judged on speed and output, so delegating to the AI is the rational choice. AI-assisted wrong answers are more polished, so reviewers miss them. Experts copy an agent's lean without noticing, and better models make this harder to see because their mistakes become rarer. An organisation that puts a person in front of an AI's recommendation and calls it human oversight usually has no way of knowing whether that person is judging the recommendation or approving it.

Judgement Gate already records the things that would tell them. It knows how often a person agreed with the AI before seeing its answer, how often they switched when they disagreed, whether their stated confidence meant anything, and, once outcomes are known, who turned out right in which areas. Gathered across a team, those records become a measure of whether oversight is real. That measure is the larger product.

## Why organisations will need it

Regulators are starting to ask for exactly this. Article 14 of the EU AI Act requires high-risk AI systems to be built so that the people overseeing them can remain aware of the tendency to rely too much on the system's output, and it names automation bias explicitly. High-risk uses include credit scoring, recruitment, education and access to essential services. The Digital Omnibus (Regulation (EU) 2026/1744) moved the deadline for these systems from August 2026 to 2 December 2027, and to August 2028 for AI built into regulated products such as medical devices, which leaves a year for firms to work out how they will show oversight works. In the UK, the FCA published guidance in October 2026 on good and poor practice with AI in financial services, which keeps firms responsible for customer outcomes under the Consumer Duty, and the Mills Review raised concerns about AI giving advice-like financial guidance.

A firm that can show its staff form their own view before the AI answers, and can produce data on how often they catch the AI's mistakes, has evidence to put in front of a regulator. A firm without it has a policy document. Approval logs alone do not settle the question, since a high agreement rate could mean the AI is very good or that nobody is checking. The only way to tell the two apart is to measure how often people catch errors that are known to be there, which is why error drills are part of the design below.

A search in November 2026 found academic proposals for measuring oversight, such as an Oversight Quality Index built on override rate, catch rate and calibration, and a good deal of consultancy guidance, but no product that measures it this way. That should be checked properly before any pitch.

## Who it is for

The same core serves three groups, and the order they are approached in matters.

Individuals come first, through the tools that exist now. Their job changes, though. They are less the end product and more the instrument for gathering evidence and the way people first meet the idea.

Organisations where a person signs off on an AI's recommendation are the main product. Financial advice and lending, clinical decision support, hiring, legal review and insurance claims are the obvious places, because the decisions matter, outcomes can eventually be checked, and regulation is pushing them to show oversight.

Education is the third, where the evidence from Bastani and colleagues and from Shen and Tamkin makes answering first and learning first an obvious fit for AI tutors. Schools and universities also make good trial partners, because the tasks have right answers and the students are a willing population.

## How the design changes

**Error drills.** An organisation can mix cases with known, planted AI mistakes into practice sessions, much as phishing simulations test whether staff spot a fake email. The share of planted errors that people catch is the most direct measure of oversight there is, and it is the one approval logs cannot give. Drills run on practice cases, never on live decisions, and staff are told they exist even if they are not told which cases they are.

**An oversight report for teams.** The team view shows agreement rate, switch rate after disagreeing, catch rate on drills, calibration, how often the gate is skipped, and how these change over months, since engagement tends to fade. It is written to be handed to a compliance team or a regulator, with the method explained in plain language, and it maps each measure to the requirement it supports, such as Article 14's awareness of automation bias.

**Privacy built into the team view.** If people think their individual takes are being watched, they will write safe takes or skip the gate, and the measure stops meaning anything. So an individual's takes stay on their own machine or in their own account, the organisation sees only aggregated figures for groups above a minimum size, and anything more detailed needs the person's consent. This also keeps the tool on the right side of data protection law.

**Hidden takes as the default.** The sycophancy research shows that a model which can see the user's view leans towards it, and leans further the more certain the user sounds. For organisations, the gate sits between staff and the model, the way the proxy does now, so the model never sees the take. The Claude Code hook, where the model can see the take, stays as the lightweight personal option.

**A gate that adapts.** Buçinca and colleagues (2026) found that support adapted to each person's skill beat a fixed approach. The ledger already holds what is needed, so the gate can press harder in areas where a person's record shows they defer too readily or are poorly calibrated, and step back where they reliably judge well. This also answers the strongest objection to the tool, which is that people dislike friction and drop it.

**A third choice after reading the answer.** A person used to record only that they kept their view or switched. Research on advice shows that averaging the two views often beats picking one, so a "moved partway" option gives a more honest record and matches how the advice literature measures influence.

**A check before work goes out.** Many important judgements never look like decisions. They sit inside ordinary requests for help with the task at hand, such as tidying the phrasing of a report that quotes statistics, and the model helps with that task without asking whether the work will hold up once others read it. A gate that only fires on prompts that look like decisions misses these entirely. The review step, started with `!review` or when someone says they are about to send, publish or submit something, asks the person what a critical reader would attack and has them answer first, and then has the model read the work as an opponent would. In the proxy and the extension the model never sees the person's answer, so its critique is independent of it. [writing/taking-ai-help-as-confirmation.md](writing/taking-ai-help-as-confirmation.md) describes the case that prompted this.

**An independent judge.** Whether the AI agreed with the take used to be judged by a separate model call in the proxy only, while in the Claude Code path the answering model marked its own work. Any figure that goes in front of a regulator has to come from an independent judge, ideally from a different provider to the model being judged.

**Outcomes that are honest about luck.** A good decision can turn out badly, so "who was right" is noisy and calibration needs a reasonable number of resolved decisions before it means anything. The report says when a figure rests on too few cases, and uses a proper scoring rule such as the Brier score rather than raw percentages.

## What is built so far

Each of the changes above now exists in a first form that individuals and a trial can use, without any hosted service.

- **Error drills.** `judgement-gate drill` runs a file of practice cases with planted mistakes. Each person answers first, judges the AI's answer, and sees the explanation afterwards. An example set on reporting statistics is in `drills/`.
- **The team view.** `judgement-gate summary` exports monthly counts with no text or ids, and `judgement-gate team` combines them into a report in the same design as the personal one. It refuses groups of fewer than five people and explains how the figures relate to Article 14.
- **Hidden takes.** These are already the default in the proxy and the extension. The README now says plainly that the Claude Code hook is the weaker setup.
- **The adaptive gate.** The gate asks for confidence with every take when a person's record shows they often switch or are poorly calibrated. It steps back to once a day for a long, well-calibrated record. It works the same way in every adapter and in the extension.
- **"Moved partway".** This is a third choice everywhere a final choice is recorded.
- **The review step.** This runs in the Claude Code hook, the proxy, the MCP instructions and the extension.
- **The independent judge.** It works with any OpenAI-compatible endpoint, such as Gemini or OpenAI, and is used by the proxy and by a new Claude Code hook that runs when Claude finishes answering. Every verdict records who made it, and the report marks the ones the answering model made itself.
- **Honest outcomes.** The personal and team reports show a Brier score and say when a band or score rests on too few decisions.

What remains is everything that depends on the trial: a hosted gateway for organisations, accounts, consent flows beyond the counts-only summary, and drills and summaries inside the browser extension.

## What has to be true first

None of this has evidence yet, and the biggest risk is that people will not put up with the friction, given that the reflective arm in BIT's study lost a third of its participants. So the order of work follows the evidence rather than the ambition.

The first step is a trial with one partner, ideally a finance or advice team or a university course. It would compare people working with and without the gate, and measure how often they catch planted AI errors, how calibrated they become, how many keep using it after a few weeks, and how long decisions take. The Behavioural Insights Team would be a natural collaborator, since the trial tests the timing their own report recommends, and a good result is publishable in its own right.

The second step is the team view and error drills, built as the things that trial needs rather than as a finished product, together with the independent judge and the privacy rules above.

The third step, if the trial shows the gate works and people keep using it, is a hosted version for organisations, with accounts, a gateway that sits in front of their AI provider, the oversight report, and the security and data protection work a regulated customer will ask for.

Until the trial reports, the personal tools stay as they are, apart from the design changes above that the trial itself needs. Building more adapters makes the tool better without reaching the people it would help most.

## Sources for this document

- EU AI Act, Article 14 on human oversight, and the Digital Omnibus deadlines: [Gibson Dunn](https://www.gibsondunn.com/eu-ai-act-omnibus-agreement-postponed-high-risk-deadlines-and-other-key-changes/), [Cooley](https://cdp.cooley.com/digital-ai-omnibus-delays-key-deadlines-introduces-new-rules/), and on automation bias in the Act, [arXiv 2502.10036](https://arxiv.org/abs/2502.10036)
- FCA guidance on AI in financial services (October 2026) and the Mills Review: [Latham and Watkins](https://www.lw.com/en/insights/fca-issues-guidance-for-firms-on-their-use-of-ai), [Freeths](https://www.freeths.co.uk/insights-events/legal-articles/2026/fca-s-mills-review-agentic-ai-consumer-duty-and-the-future-of-financial-services/)
- Measuring oversight and the limits of approval logs: [Oversight Quality Index preprint](https://www.alphaxiv.org/abs/2609.measuring-oversight-ai-decision-systems), [DLA Piper](https://www.dlapiper.com/en/insights/publications/law-in-tech/2026/human-oversight-in-automated-decision-making)
- The studies behind the design changes are in [RESEARCH.md](RESEARCH.md).

The regulatory summaries come from law-firm write-ups rather than the primary texts, so the exact wording should be checked against the regulation and the FCA's own pages before it is quoted to anyone.
