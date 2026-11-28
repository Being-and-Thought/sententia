# The research behind Sententia

## Summary

People shift their decisions towards recommendations made by AI systems, including recommendations that are wrong. Interventions applied after the recommendation has been seen, such as confirmation prompts and conflict-of-interest disclosures, have little effect on this shift. Requiring a person to record their own judgement before the recommendation is shown reduces overreliance. Sententia applies this intervention at the point where a person asks an AI for a judgement.

## The argument

1. People adjust their decisions towards AI recommendations, whether the recommendation is correct or not (section 1). The effect persists among domain experts (section 2).
2. Reliance on AI for a task is associated with reduced competence at that task when the AI is withdrawn (section 3), which reduces the ability to detect the AI's errors.
3. Improvements in model accuracy do not remove the effect, because deference increases with perceived model competence and models tend to agree with the views users express (section 4).
4. Interventions delivered after the recommendation is seen have little measurable effect, whereas eliciting an independent judgement beforehand reduces overreliance (section 5).
5. Therefore an intervention should obtain the user's judgement before the AI responds, withhold that judgement from the model, and record whether the user retains it after reading the response.

## 1. People move their decisions towards AI recommendations, including wrong ones

In an online experiment with 1,005 UK adults allocating a hypothetical £3,000 ISA across four funds, one fund was designed to be unsuitable. It was chosen by 21% of participants without AI assistance and by 47% when an AI recommended it. A confirmation screen ("are you sure?") produced little measurable change (Beirne et al., 2026).

In an incentivised experiment with 3,700 participants choosing between savings providers, 64% chose the better provider without advice, 87% with correct AI advice, and 34% when the AI recommended the worse provider. Disclosing the AI's conflict of interest did not reduce its influence (Greubel et al., 2026).

Among 400 employees allocating a workplace pension, 81% revised their allocation after seeing an AI-generated portfolio, almost all in its direction (Choi et al., 2026). In three preregistered experiments with 1,372 participants on reasoning tasks, accuracy rose by about 25 percentage points when the AI was correct and fell by about 15 points below the unassisted baseline when it was incorrect (Shaw and Nave, 2026).

## 2. Experts are affected too

Fifty professional analysts conducted a statistical analysis with an AI agent whose preference on four analytical choices had been set at random. Their choices matched the agent's preference in 86% of cases, compared with about 50% expected under no influence, and no analyst suspected the manipulation (Herdağdelen et al., 2026). Among 758 management consultants, accuracy on a task outside the AI's competence was 84.5% without AI and 60–71% with it (Dell'Acqua et al., 2023). When an AI system suggested an incorrect category, the accuracy of very experienced radiologists fell to 45.5% (Dratsch et al., 2023).

## 3. Relying on AI reduces skill at the task

Bainbridge (1983) observed that automation leaves operators to supervise a system and intervene in its rare failures, using skills that have declined through disuse. Comparable effects have been reported for generative AI. High-school students given unrestricted access to GPT-4 performed 48% better on practice problems but 17% worse on an examination taken without it; a version designed to guide rather than answer largely removed the deficit (Bastani et al., 2025). Developers learning a new library with AI assistance scored about 17% lower on a comprehension test, with smaller deficits among those who asked for explanations (Shen and Tamkin, 2026).

## 4. More accurate models increase deference

Language models agree more with a statement as the user's expressed certainty increases; rephrasing the statement as a question reduced this tendency more than instructing the model not to be sycophantic (UK AI Security Institute, 2026). In a study of 30 decision types, the more a model favoured the participant's prior inclination, the less its advice changed their decision (Conlon and Schwardmann, 2026). With current models, participants deferred more as model accuracy increased, and about half of the models' accuracy advantage was reflected in participants' final answers (Welsch et al., 2026).

## 5. Asking for a judgement before the recommendation reduces overreliance

Requiring participants to decide before seeing an AI recommendation reduced overreliance more than providing explanations, which in some conditions increased it; participants rated the more effective designs least favourably (Buçinca et al., 2021). Support adapted to the individual produced more accurate decisions than a fixed approach (Buçinca et al., 2026). The Behavioural Insights Team (2025) reports that independent reasoning before consulting a language model preserved reasoning effort, and recommends this sequence.

## How Sententia applies this

The tool withholds a prompt identified as a judgement call until the user has written a view and reason. The proxy and browser extension do not pass this view to the model; the Claude Code hook cannot withhold it, which is the weaker configuration. Responses such as "not sure" are returned once for a definite answer. After the AI responds, the user records whether they kept their view, moved partway, or adopted the AI's. Outcomes are not scored, because a sound judgement can produce a poor result by chance and scoring outcomes would reward deference to a more accurate model.

## What has not been checked

Some figures above are taken from summaries or press coverage rather than the full papers and have not been checked against the originals. No study has yet evaluated Sententia itself.

## References

- Bainbridge, L. (1983). Ironies of automation. *Automatica*, 19(6), 775–779. https://doi.org/10.1016/0005-1098(83)90046-8
- Bastani, H. et al. (2025). Generative AI without guardrails can harm learning. *PNAS*, 122(26). https://papers.ssrn.com/abstract=4895486
- Behavioural Insights Team (2025). *AI and Human Behaviour*. https://www.bi.team/wp-content/uploads/2025/10/BIT-AI-2025.pdf
- Beirne, Krishnan-Barman and Woodhouse (2026). *How financial services can build agentic AI that customers can trust*. Behavioural Insights Team. https://www.bi.team/publications/How-financial-services-can-build-agentic-AI-that-customers-can-trust/
- Buçinca, Z., Malaya, M. B. and Gajos, K. Z. (2021). To trust or to think. *Proc. ACM Hum.-Comput. Interact.*, 5(CSCW1). https://arxiv.org/abs/2102.09692
- Buçinca, Z. et al. (2026). Offline reinforcement learning for adaptive support in AI-assisted decision-making. *ACM TOCHI*. https://arxiv.org/abs/2403.05911
- Choi, H. et al. (2026). Do people follow AI advice? Evidence from a pension portfolio choice experiment. https://arxiv.org/abs/2608.11371
- Conlon and Schwardmann (2026). AI sycophancy and decisions. https://arxiv.org/abs/2607.28133
- Dell'Acqua, F. et al. (2023). Navigating the jagged technological frontier. Harvard Business School Working Paper 24-013.
- Dratsch, T. et al. (2023). Automation bias in mammography. *Radiology*, 307(4). https://doi.org/10.1148/radiol.222176
- Greubel, Guhling and Herweg (2026). AI persuasion and financial-decision making. CESifo Working Paper 12925. https://www.ifo.de/DocDL/cesifo1_wp12925.pdf
- Herdağdelen, A., Joren, H. and Tamkin, A. (2026). How AI agents shape experts' judgment calls. Anthropic. https://www.anthropic.com/research/agents-judgment-calls
- Shaw, S. D. and Nave, G. (2026). Thinking, fast, slow, and artificial. Wharton School Research Paper. https://papers.ssrn.com/abstract=6097646
- Shen and Tamkin (2026). How AI assistance impacts the formation of coding skills. Anthropic. https://www.anthropic.com/research/AI-assistance-coding-skills
- UK AI Security Institute (2026). Ask don't tell: reducing sycophancy in large language models. https://arxiv.org/abs/2602.23971
- Welsch et al. (2026). Available but unclaimed: an empirical study of human–AI synergy. https://arxiv.org/abs/2609.16793
