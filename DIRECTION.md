# Where Sententia is going

## Summary

Sententia currently runs as a personal tool. A second use is in organisations where staff review and approve recommendations made by AI systems. In that setting, the record Sententia keeps could help show whether reviewers form their own judgement or mainly approve what the AI proposes. This use depends on a trial that has not yet been run.

## The problem in organisations

Many organisations place a person between an AI recommendation and the final decision, for example in financial advice, lending, insurance claims, hiring and clinical decision support. An approval log records that the person signed off, but not how they reached the decision. A high rate of agreement with the AI is consistent both with an accurate AI and with a reviewer who is not checking it, and the log alone cannot distinguish the two.

## What the record measures

For each judgement call, Sententia records whether the reviewer wrote their own view before seeing the AI's answer, whether the AI agreed with that view, and whether the reviewer kept their view, moved partway or adopted the AI's after reading it. Error drills add a second measure: practice cases containing AI answers with known, planted mistakes, from which the share of mistakes caught can be calculated. Drills are run on practice cases only and never on live decisions.

## Regulatory context

Article 14 of the EU AI Act requires high-risk AI systems to be designed so that the people overseeing them can remain aware of the tendency to rely too much on the system's output. According to law-firm summaries of the Digital Omnibus (Regulation (EU) 2026/1744), the obligations for most high-risk systems apply from 2 December 2027, from 2 August 2028 for AI built into regulated products, and from 2 August 2030 for systems used by public authorities. In the UK, the FCA's guidance of 19 October 2026 applies existing rules, including the Consumer Duty, to firms' use of AI, and states that firms remain responsible for AI services they outsource. A record of independent judgement and caught errors may form part of the evidence a firm uses to show oversight; the legislation does not require any particular tool. The wording of these requirements should be checked against the primary texts before it is relied on.

## Privacy in a team setting

If reviewers believe their individual views are being monitored, they may write cautious views or skip the step, which would make the record less informative. Individual views therefore stay on each person's machine. A team report combines monthly counts only, contains no text, and requires at least five people.

## Current state

The personal tools, error drills, counts-only team summaries and an independent judge exist in a first form. There is no hosted service, and no evidence yet that the approach improves decisions.

## Next steps

1. A trial with one partner, such as an advice team or a university course, comparing people working with and without Sententia. Outcome measures would include the share of planted errors caught, how often people keep their view when the AI disagrees, continued use after several weeks, and time per decision.
2. If the trial shows a benefit and people continue to use it, a hosted version for organisations with accounts, a gateway in front of their AI provider and the team report.

The main risk is that people find the extra step tiresome and stop using it. In a Behavioural Insights Team experiment, 94% of the control group finished, compared with 70% of those required to consult an AI and 65% of those required to use an AI that asked them to reflect rather than giving answers.

## Sources

- EU AI Act and Digital Omnibus: [Gibson Dunn](https://www.gibsondunn.com/eu-ai-act-omnibus-agreement-postponed-high-risk-deadlines-and-other-key-changes/), [Cooley](https://cdp.cooley.com/digital-ai-omnibus-delays-key-deadlines-introduces-new-rules/)
- FCA guidance: [Latham and Watkins](https://www.lw.com/en/insights/fca-issues-guidance-for-firms-on-their-use-of-ai)
- Studies: [RESEARCH.md](RESEARCH.md)
