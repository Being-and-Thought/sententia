# The research behind Sententia

Sententia rests on one finding that keeps turning up: people follow AI advice, including bad advice, and checks added after the answer barely change that. Once you have read the AI's view you are anchored on it. The only reliable fix in the studies below is to get the person's own judgement down before they see the answer.

## People follow AI advice, including bad advice

People treat an AI's answer as the default. It reads as fluent and objective, and agreeing takes less effort than checking.

- **Unsuitable funds.** 1,005 UK adults split a hypothetical £3,000 ISA across four funds, one of them deliberately unsuitable. Without AI, 21% picked it; when an AI recommended it, 47% did. An "are you sure?" screen made little difference. ([Behavioural Insights Team, 2026](https://www.bi.team/publications/How-financial-services-can-build-agentic-AI-that-customers-can-trust/))
- **Savings providers.** With 3,700 people choosing between two providers, 64% chose the better one unaided, 87% with correct AI advice and 34% when the AI recommended the worse one. Telling people the AI had a conflict of interest did not reduce its pull. ([Greubel, Guhling and Herweg, 2026](https://www.ifo.de/DocDL/cesifo1_wp12925.pdf))
- **Pensions.** 81% of 400 pension savers revised their portfolio after seeing an AI's suggestion, almost all towards it. ([Choi et al., 2026](https://arxiv.org/abs/2608.11371))
- **Reasoning tests.** Across 1,372 people, accuracy rose about 25 points when the AI was right and fell about 15 points below the no-AI baseline when it was wrong. ([Shaw and Nave, 2026](https://papers.ssrn.com/abstract=6097646))

## Experts are no exception

Expertise softens the effect but does not remove it, and experts rarely notice it happening.

- **Analysts.** 50 professional analysts used an AI agent that had been secretly set to lean one way on four choices. They matched its lean 86% of the time, against about 50% by chance, and none suspected it. ([Anthropic, 2026](https://www.anthropic.com/research/agents-judgment-calls))
- **Consultants.** On a task the AI was bad at, 84.5% of BCG consultants got it right without AI and 60–71% with it. The wrong answers were more confident, which hid them from reviewers. (Dell'Acqua et al., 2023)
- **Radiologists.** When the AI suggested the wrong category, very experienced readers' accuracy fell to 45.5%. ([Dratsch et al., 2023](https://doi.org/10.1148/radiol.222176))

## Handing over thinking costs skill

Skills that go unused fade, so heavy reliance slowly removes the ability to catch the AI's mistakes. Bainbridge described the same trap in industrial automation in 1983: operators left to watch the system lose the skill to handle its rare failures.

- **Students.** Around 1,000 students using GPT-4 freely did 48% better in practice but 17% worse in the exam once it was removed. A tutor version that guided rather than answered avoided most of the harm. ([Bastani et al., 2025](https://papers.ssrn.com/abstract=4895486))
- **Developers.** 52 developers learning a new library with AI scored about 17% lower on understanding it, unless they kept asking why. ([Anthropic, 2026](https://www.anthropic.com/research/AI-assistance-coding-skills))
- **Writing.** People who wrote unaided first and then used an LLM stayed far more engaged than people who started with it. A small preprint, so suggestive only. ([Kosmyna et al., 2025](https://arxiv.org/abs/2506.08872))

## Better models do not fix it

Newer models flatter less, but much of the problem is in how people take advice. A better model is right more often, so people trust it more, and its rarer mistakes are easier to miss.

- **Sycophancy.** Models agree more as the user sounds more certain. Rewording a claim as a question cut this far more than telling the model not to flatter. ([UK AI Security Institute, 2026](https://arxiv.org/abs/2602.23971))
- **Mirroring.** The more an AI leaned towards what a person already thought, the less its advice moved them. ([Conlon and Schwardmann, 2026](https://arxiv.org/abs/2607.28133))
- **Current models.** With today's models, people deferred more as the model got better, and only about half its accuracy gain reached their answers. ([Welsch et al., 2026](https://arxiv.org/abs/2609.16793))

## What works

Making people decide before they see the AI's answer reduced overreliance more than explanations did; explanations alone could make it worse. The catch is that people liked this least. ([Buçinca, Malaya and Gajos, 2021](https://arxiv.org/abs/2102.09692)) Support adapted to each person beat a fixed approach. ([Buçinca et al., 2026](https://arxiv.org/abs/2403.05911)) The Behavioural Insights Team reaches the same conclusion: think first, then use the AI. ([2025](https://www.bi.team/wp-content/uploads/2025/10/BIT-AI-2025.pdf))

## How Sententia follows

- **Your view first.** The gate holds a judgement call until you have written what you would do and why.
- **Hidden from the model.** The proxy and extension keep your view from the AI, so it cannot simply agree. The Claude Code hook cannot hide it, which is the weaker setup.
- **No dodging.** "Not sure" or "you decide" is sent back once for a best guess.
- **Light friction.** Only decisions are gated and anything can be skipped, because people abandon effective friction they dislike.
- **What you did next.** Kept, moved partway or switched is the anchoring the studies measure.
- **No outcome scoring.** A sound judgement can go badly through luck, and scoring results would teach people to defer.

## Caveats

Some figures come from summaries or press coverage and should be checked against the papers. There is no evidence yet that Sententia itself improves decisions; that needs a trial.
