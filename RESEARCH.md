# The research behind Sententia

People defer to AI. Its answers sound fluent and confident, its suggestion becomes the default, and checking it is effort. Skills that go unused fade, so people slowly lose what they would need to catch its mistakes (Bainbridge, 1983, saw the same in industrial automation). Better models do not fix this: people trust a model more as it improves, and its rarer mistakes are easier to miss.

Warnings shown after the answer barely help, because by then people are anchored on it. What helps is getting their own judgement down first.

## People follow AI advice, including bad advice

- An AI recommending an unsuitable fund raised the share choosing it from 21% to 47%; an "are you sure?" screen made little difference. ([Behavioural Insights Team, 2026](https://www.bi.team/publications/How-financial-services-can-build-agentic-AI-that-customers-can-trust/))
- With 3,700 people choosing a savings provider, correct AI advice raised good choices from 64% to 87%, and an AI told to recommend the worse one cut them to 34%. Disclosing its conflict of interest did not help. ([Greubel, Guhling and Herweg, 2026](https://www.ifo.de/DocDL/cesifo1_wp12925.pdf))
- 81% of 400 pension savers revised their portfolio towards an AI's suggestion. ([Choi et al., 2026](https://arxiv.org/abs/2608.11371))
- Accuracy rose about 25 points when the AI was right and fell about 15 below baseline when it was wrong. ([Shaw and Nave, 2026](https://papers.ssrn.com/abstract=6097646))

## Experts too

- Professional analysts matched a hidden lean planted in an AI agent 86% of the time, and none suspected it. ([Anthropic, 2026](https://www.anthropic.com/research/agents-judgment-calls))
- On a task outside the AI's competence, consultants were right 84.5% of the time without it and 60–71% with it. (Dell'Acqua et al., 2023)
- Wrong AI suggestions cut experienced radiologists' accuracy to 45.5%. ([Dratsch et al., 2023](https://doi.org/10.1148/radiol.222176))

## Offloading costs skill

- Students using unrestricted GPT-4 scored 17% lower in the exam once it was taken away; a guided tutor version avoided most of the harm. ([Bastani et al., 2025](https://papers.ssrn.com/abstract=4895486))
- Developers learning a library with AI scored about 17% lower on comprehension, unless they kept asking why. ([Anthropic, 2026](https://www.anthropic.com/research/AI-assistance-coding-skills))
- Using an LLM after writing unaided cost far less engagement than starting with it (small preprint). ([Kosmyna et al., 2025](https://arxiv.org/abs/2506.08872))

## Current models

- Models agree more as the user sounds more certain, and rewording a claim as a question reduced this more than telling the model not to be sycophantic. ([UK AI Security Institute, 2026](https://arxiv.org/abs/2602.23971))
- The more sycophantic the AI, the less its advice moved people. ([Conlon and Schwardmann, 2026](https://arxiv.org/abs/2607.28133))
- People deferred more as the model got better, and only about half its accuracy gain reached their answers. ([Welsch et al., 2026](https://arxiv.org/abs/2609.16793))

## What works

Making people decide before seeing the AI's answer reduced overreliance more than explanations did, though people liked it least ([Buçinca, Malaya and Gajos, 2021](https://arxiv.org/abs/2102.09692)). Support adapted to each person beat a fixed approach ([Buçinca et al., 2026](https://arxiv.org/abs/2403.05911)). BIT reaches the same view: think first, then use the AI ([2025](https://www.bi.team/wp-content/uploads/2025/10/BIT-AI-2025.pdf)).

## How the design follows

- **View first:** the gate holds a judgement call until you have written one.
- **Hidden view:** the proxy and extension keep your view from the model, so it cannot mirror you. The Claude Code hook cannot hide it, which is the weaker setup.
- **No vague takes:** "not sure" or "you decide" is sent back once.
- **Light friction:** only decisions are gated, and any prompt can be skipped, because people drop effective friction they dislike.
- **Kept, partway or switched:** what you did after a disagreement is the anchoring the studies describe.
- **No scoring of outcomes:** a sound judgement can go badly through luck, and scoring results would teach people to defer.

## Caveats

Some studies could only be read in summary, and their figures should be checked against the papers. There is no evidence yet that Sententia itself improves decisions; that needs a trial.
