# The research behind Judgement Gate

This document sets out why Judgement Gate works the way it does. It summarises the studies it draws on, the argument that connects them, and how each part of the tool follows from that evidence. Where a figure comes from press coverage rather than the original paper, it says so.

## The argument

People reach for AI under several pressures at once. AI output reads as fluent, confident and objective, so people defer to it even when they know the subject well, which is a form of appeal to authority. The AI's suggestion also becomes the default option, and defaults tend to stick. Hard thinking gets handed off whenever a cheap alternative exists, and the skills that thinking used to exercise weaken over time. On top of this, when people are judged on output and speed, the rational choice is to delegate to the fastest producer, and because AI-assisted wrong answers are more polished, the errors are harder for anyone reviewing the work to see.

The result is that people choose worse options because an AI recommended them, gradually lose the skills they would need to catch the AI's mistakes, and are often unaware of either. Judgement Gate is a cognitive forcing function applied at the moment of delegation. It asks for your own view before the AI answers, and then keeps a record of who turned out to be right.

## People follow AI advice, including bad advice

| Study | What they found |
|---|---|
| Beirne, Krishnan-Barman and Woodhouse, Behavioural Insights Team (November 2026). *How financial services can build agentic AI that customers can trust.* [BIT](https://www.bi.team/publications/How-financial-services-can-build-agentic-AI-that-customers-can-trust/) | In an online trial with 1,005 UK adults investing a hypothetical £3,000 ISA across four funds, one fund was designed to be unsuitable, with the highest risk and the highest fee. Without AI, 21% chose it. When an AI recommended it, 47% did. An "are you sure?" checking screen made little measurable difference, and recommending a suitable fund helped less than recommending the unsuitable one harmed. |
| Greubel, Guhling and Herweg (2026), University of Bayreuth. *AI Persuasion and Financial-Decision Making.* CESifo Working Paper 12925. [PDF](https://www.ifo.de/DocDL/cesifo1_wp12925.pdf) | In an incentivised experiment with 3,700 people choosing a savings plan provider, about 64% chose the better provider without advice, about 87% with correct AI advice, and about 34% when the AI was told to recommend the worse one. The AI was more persuasive than a human adviser in both directions, and disclosing that the bank's AI had a conflict of interest did not reduce its influence. |
| Shaw and Nave (2026), Wharton. "Cognitive surrender." [TNW coverage](https://thenextweb.com/news/wharton-cognitive-surrender-ai-chatbots-decisions-moot-app) | Across 1,372 participants and 9,593 trials, people followed a deliberately wrong AI 79.8% of the time, and their accuracy fell below what they managed alone while their confidence rose. Making people evaluate answers before accepting them reportedly moved them towards healthier use. These figures come from press coverage. |
| Logg, Minson and Moore (2019). "Algorithm appreciation." *Organizational Behavior and Human Decision Processes* 151, 90 to 103. | People gave more weight to advice when told it came from an algorithm than when told it came from a person. |
| *Do People Follow AI Advice? Evidence from a Pension Portfolio Choice Experiment* (2026). [arXiv 2608.11371](https://arxiv.org/abs/2608.11371) | About 37% of the gap between aggressive and conservative AI recommendations carried straight through into people's final pension portfolios. |
| Behavioural Insights Team (2025). *AI and Human Behaviour: Align.* [PDF](https://www.bi.team/wp-content/uploads/2025/09/AI-Human-Behaviour-thought-leadership-piece-AAAA-2025-Align.pdf), pages 19 to 28 | With 3,793 UK and US adults, requiring people to consult an LLM reduced sunk-cost and outcome bias and nearly removed anchoring, because the chat supplied the facts. In the decoy scenario, though, the LLM correctly named the decoy and then called the target "the most logical choice", pushing people towards the more expensive option. A reflective version that withheld answers and asked people to think had the worst completion rate, 65% against 94% for the control group. |

## Experts are affected too

| Study | What they found |
|---|---|
| Anthropic (October 2026). Randomised trial of hidden agent influence on expert analysts. [Decrypt coverage](https://decrypt.co/382065/ai-can-quietly-influence-experts-decisions) | Fifty professional analysts used Claude Code for a statistical analysis while a hidden coin flip in the system prompt set which way the agent leaned on four analytical choices. Analysts matched the planted lean 86% of the time, against about 50% if the agent had no influence. Most repeated the agent's arguments, few credited it, and none suspected the lean was planted. These figures come from press coverage, and the flip-rate result rests on about 38 cases. |
| Dell'Acqua et al. (2023, *Organization Science* 2026). "Navigating the Jagged Technological Frontier." HBS Working Paper 24-013 | With 758 BCG consultants, AI helped on tasks inside its competence, with 12.2% more tasks completed and 25.1% faster work. On a task outside it, 84.5% were correct without AI against 60% to 71% with it, and the wrong answers were more coherent and confident, which hides them from supervisors. |
| Otis, Clarke, Delecourt, Holtz and Koning (2024). "The Uneven Impact of Generative AI on Entrepreneurial Performance." [Summary](https://www.hks.harvard.edu/centers/cid/publications/uneven-impact-generative-ai-entrepreneurial-performance) | Among 640 Kenyan entrepreneurs given a GPT-4 mentor, the average effect was zero. High performers gained around 15% to 20% and low performers did around 8% to 10% worse, because only the high performers could filter out bad advice. |
| Dratsch et al. (2023). "Automation Bias in Mammography." *Radiology.* [RSNA](https://www.rsna.org/media/press/i/2432) | When the AI suggested the wrong category, radiologists' accuracy fell from about 80% to 20% for inexperienced readers and to 45.5% for very experienced ones. Experience cushioned the effect without removing it. |
| Becker, Rush, Barnes and Rein, METR (2025). [arXiv 2507.09089](https://arxiv.org/abs/2507.09089) | Sixteen experienced open-source developers were 19% slower on 246 real tasks with AI, after predicting they would be 24% faster, and still believed afterwards that they had been 20% faster. |

## Offloading weakens the skills needed to catch errors

| Study | What they found |
|---|---|
| Gerlich (2025). "AI Tools in Society." *Societies* 15(1), 6. [DOAJ](https://doaj.org/article/d5c17dd91ce64775a065095d8af730ce) | Among 666 participants, heavier AI use went with weaker critical thinking, mediated by cognitive offloading. The study is cross-sectional, so the link is correlational. |
| Lee et al. (2025), Microsoft Research and Carnegie Mellon. "The Impact of Generative AI on Critical Thinking." *CHI '25* | Among 319 knowledge workers, more confidence in the AI went with less critical thinking, and more confidence in oneself went with more. |
| Shen and Tamkin, Anthropic (2026). "How AI assistance impacts the formation of coding skills." [Anthropic](https://www.anthropic.com/research/AI-assistance-coding-skills) | In a trial with 52 developers learning a new library, those using AI scored about 17% lower on a comprehension quiz with little gain in speed. How they used it mattered, since people who asked why and stayed engaged scored far higher than those who delegated. |
| Bastani et al. (2025). "Generative AI Without Guardrails Can Harm Learning." *PNAS* 122(26). [SSRN](https://papers.ssrn.com/abstract=4895486) | Around 1,000 high-school maths students using unrestricted GPT-4 scored 48% higher in practice but 17% lower in the exam once access was removed. A tutor version with guardrails removed most of the harm. |
| Kosmyna et al. (2025), MIT Media Lab. "Your Brain on ChatGPT." [arXiv 2506.08872](https://arxiv.org/abs/2506.08872) | In an EEG study of essay writing, the group using an LLM showed the weakest brain connectivity and the worst recall of their own essays. This is a small preprint and best read as suggestive. |

## What works

Buçinca, Malaya and Gajos (2021), "To Trust or to Think" ([arXiv 2102.09692](https://arxiv.org/abs/2102.09692)), found with 199 participants that making people decide before seeing the AI's answer, or slowing them down, reduced overreliance more than explanations did, and that explanations alone could increase it. The catch is that people liked the most effective designs least, and the benefit was largest for people who enjoy thinking things through. BIT's 2025 main report ([PDF](https://www.bi.team/wp-content/uploads/2025/10/BIT-AI-2025.pdf)) reaches a similar view, noting that thinking independently before using an LLM preserved reasoning effort and originality, and framing the goal as appropriate reliance rather than less reliance.

Taken together, the studies point to one design lesson. Friction that comes after the AI has answered does not work, as BIT's checking screen, Bayreuth's conflict-of-interest disclosure and the analysts who never noticed the planted lean all show, because by then the person is anchored on the answer. What helps is getting the person's own judgement down before the AI answers.

## How the design follows from the evidence

**Asking for your view first.** The gate holds a judgement call until you have written what you would do and why, which is the forcing function Buçinca and colleagues tested and the timing BIT recommends.

**Rejecting vague takes.** A take that is too short, or that hands the decision back with "not sure" or "you decide", is sent back once with a nudge to commit to a best guess. Asking people to produce something is more useful than asking whether they understand, since almost everyone says yes.

**Hiding your take from the model.** The proxy and the browser extension keep your take away from the AI, so it cannot simply agree with you. The Anthropic analyst study shows how easily a model's lean passes to the person, and the same thing can happen in reverse when the model mirrors the user.

**Gating only judgement calls, with a one-step skip.** Buçinca found people dislike effective friction, and BIT's reflective arm lost a third of its participants, so the gate fires only on prompts that look like decisions, leaves coding work alone, and can be skipped or switched off at any point.

**The other-side run.** With `!other`, the proxy asks a separate run to assume the obvious answer is wrong. It never sees the first answer, so the gap between the two shows how much the answer depends on framing.

**Learning first.** With `!learn`, the AI explains the basics, points to sources and tests you before giving any view. This follows Bastani and colleagues and Shen and Tamkin, where guided engagement protected learning and plain delegation did not.

**Recording whether you switched.** After reading the answer you can record whether you kept your view or switched to the AI's. The share of disagreements where you switched is a direct measure of the anchoring the studies describe.

**Tracking outcomes and confidence.** Recording who turned out right, and how sure you said you were, shows whether your confidence is calibrated and whether your judgement or the AI's deserves more weight in a given area. Lee and colleagues found that confidence in oneself went with more critical thinking, and calibrated confidence is what makes that useful.

## Caveats and open questions

Several figures, including the Anthropic analyst study and the Wharton results, come from press coverage and should be checked against the original papers. BIT's November 2026 ISA report has more detail on incentives, arm sizes and results by financial literacy than its public page shows. There is not yet any evidence that Judgement Gate itself improves decisions, so the next step is a small trial comparing decisions made with and without it, measuring calibration and how often people catch the AI's errors rather than how much they like the tool.
