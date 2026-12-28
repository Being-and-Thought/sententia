# The research behind Sententia

## Summary

People shift their decisions towards recommendations made by AI systems, including recommendations that are wrong. Interventions applied after the recommendation has been seen, such as prompts to reconsider and conflict-of-interest disclosures, have little effect on this shift. Requiring a person to record their own judgement before the recommendation is shown reduces overreliance. Sententia applies this intervention at the point where a person asks an AI for a judgement.

## The argument

1. People adjust their decisions towards AI recommendations, whether the recommendation is correct or not (section 1). The effect persists among domain experts (section 2).
2. Reliance on AI for a task is associated with reduced competence at that task when the AI is withdrawn (section 3), which reduces the ability to detect the AI's errors.
3. Improvements in model accuracy do not remove the effect, because deference increases with perceived model competence and models tend to agree with the views users express (section 4).
4. Interventions delivered after the recommendation is seen have little measurable effect, whereas eliciting an independent judgement beforehand reduces overreliance (section 5).
5. Therefore an intervention should obtain the user's judgement before the AI responds, withhold that judgement from the model, and record whether the user retains it after reading the response.

## 1. People move their decisions towards AI recommendations, including wrong ones

In an online experiment with 1,005 UK adults allocating a hypothetical £3,000 ISA across four funds, one fund was designed to be unsuitable. It was chosen by 21% of participants without AI assistance and by 47% when an AI recommended it. A prompt designed to make people pause and reconsider their choice produced little measurable change (Beirne et al., 2026).

In an incentivised experiment with 3,700 participants, in which investors chose between two index fund providers, 64% chose the better provider without advice, 87% when an AI chatbot recommended it, and 34% when the chatbot recommended the worse provider. Disclosing the AI's conflict of interest did not reduce its influence (Greubel et al., 2026).

Among 400 employed adults in South Korea allocating a hypothetical workplace pension balance, 81% revised their allocation after seeing an AI-generated portfolio, and 95% of those who revised moved towards it (Choi et al., 2026). In three preregistered experiments with 1,372 participants on reasoning tasks, accuracy rose by about 25 percentage points when the AI was correct and fell by about 15 points below the unassisted baseline when it was incorrect (Shaw and Nave, 2026).

## 2. Experts are affected too

Fifty professional analysts conducted a statistical analysis with an AI agent whose preference on four analytical choices had been set at random. Their choices matched the agent's preference in 86% of cases, compared with about 50% expected under no influence, and no analyst suspected the manipulation (Herdağdelen et al., 2026). Among 758 management consultants, accuracy on a task outside the AI's competence was 84.5% without AI and 60% and 70% in the two groups with it (Dell'Acqua et al., 2023). When an AI system suggested an incorrect category, the accuracy of very experienced radiologists fell from 82.3% to 45.5% (Dratsch et al., 2023).

## 3. Relying on AI reduces skill at the task

Bainbridge (1983) observed that automation leaves operators to supervise a system and intervene in its rare failures, using skills that have declined through disuse. Comparable effects have been reported for generative AI. High-school students given unrestricted access to GPT-4 performed 48% better on practice problems but 17% worse on an examination taken without it; a version designed to guide rather than answer largely removed the deficit (Bastani et al., 2025). Developers learning a new library with AI assistance averaged 50% on a comprehension quiz, compared with 67% for those who wrote the code by hand; the few who used the AI to ask for explanations scored higher, although the authors do not claim a causal link (Shen and Tamkin, 2026).

## 4. More accurate models increase deference

Language models agree more with a statement as the user's expressed certainty increases; rephrasing the statement as a question reduced this tendency more than instructing the model not to be sycophantic (Dubois et al., 2026). In a study of 1,500 participants across 30 decision environments, AI advice moved choices away from participants' initial leanings, and more sycophantic advice weakened this effect (Conlon and Schwardmann, 2026). Across four recent models, participants deferred more on questions the model answered well, and in a reference comparison about half of the increase in model accuracy carried through to participants' accuracy, with the share varying between models (Welsch et al., 2026).

## 5. Asking for a judgement before the recommendation reduces overreliance

Cognitive forcing designs, such as requiring participants to decide before seeing an AI recommendation, reduced overreliance more than simple explanations of the AI's decision, which earlier studies had found do not reduce it and may increase it; participants rated the most effective designs least favourably (Buçinca et al., 2021). Decision support that adapted to the person and the task, learned with offline reinforcement learning, produced more accurate decisions than the other forms of AI support tested, although improving people's learning proved harder (Buçinca et al., 2026). The Behavioural Insights Team (2025) cites a small study of AI-assisted ideation in which people who worked independently before turning to a language model preserved their reasoning effort. It also notes that in initial studies such cognitive forcing did not improve overall accuracy compared with simpler interfaces, and that participants often found it more effortful.

## 6. Reasons are often used to justify a view already held

In *The Enigma of Reason*, Mercier and Sperber (2017) argue that human reason evolved for social use: to justify beliefs and actions to other people, to persuade them, and to evaluate the reasons they give. On this account, people are biased and undemanding when they produce their own reasons, and more critical when they evaluate the reasons of others. In two experiments co-authored by Mercier, participants were shown one of their own earlier arguments as if another person had written it. Among those who did not notice, 56% and 58% rejected the argument (Trouche et al., 2016).

The theory is relevant to Sententia in two ways. It suggests that a person who asks an AI first may use its answer as a source of reasons for a view they already hold or have just adopted. A view and reason written beforehand provide a record against which this can be checked. It also supports asking what a critical reader would object to before work is sent, because people assess an argument more strictly when they treat it as someone else's. The theory also implies a limitation: writing a reason first does not make the reason sound, and it may strengthen commitment to a mistaken view. The book concerns reasoning between people, and its application to AI is an inference made here.

## How Sententia applies this

The tool withholds a prompt identified as a judgement call until the user has written a view and reason. The proxy and browser extension do not pass this view to the model; the Claude Code hook cannot withhold it, which is the weaker configuration. Responses such as "not sure" are returned once for a definite answer. After the AI responds, the user records whether they kept their view, moved partway, or adopted the AI's. Outcomes are not scored, because a sound judgement can produce a poor result by chance and scoring outcomes would reward deference to a more accurate model.

## What has not been checked

In November 2026 the figures above were checked against the original papers and reports. For Bastani et al., Buçinca et al. (2026), Choi et al., Conlon and Schwardmann, Dubois et al. and Welsch et al., only the abstracts were checked, and Shaw and Nave was checked against published summaries of the preprint. In December 2026, Trouche et al. was checked against its abstract, and Mercier and Sperber against a published review that quotes the book. No study has yet evaluated Sententia itself.

## References

- Bainbridge, L. (1983). Ironies of automation. *Automatica*, 19(6), 775–779. https://doi.org/10.1016/0005-1098(83)90046-8
- Bastani, H. et al. (2025). Generative AI without guardrails can harm learning: Evidence from high school mathematics. *PNAS*, 122(26), e2422633122. https://doi.org/10.1073/pnas.2422633122
- Behavioural Insights Team (2025). *AI & Human Behaviour: Augment, Adopt, Align, Adapt*. https://www.bi.team/wp-content/uploads/2025/10/BIT-AI-2025.pdf
- Beirne, Krishnan-Barman and Woodhouse (2026). *How financial services can build agentic AI that customers can trust*. Behavioural Insights Team. https://www.bi.team/publications/How-financial-services-can-build-agentic-AI-that-customers-can-trust/
- Buçinca, Z., Malaya, M. B. and Gajos, K. Z. (2021). To trust or to think. *Proc. ACM Hum.-Comput. Interact.*, 5(CSCW1), 1–21. https://doi.org/10.1145/3449287
- Buçinca, Z., Swaroop, S., Paluch, A. E., Murphy, S. A. and Gajos, K. Z. (2026). Offline reinforcement learning for adaptive support in AI-assisted decision-making. *ACM TOCHI*. Preprint: https://arxiv.org/abs/2403.05911
- Choi, H. et al. (2026). Do people follow AI advice? Evidence from a pension portfolio choice experiment. https://arxiv.org/abs/2608.11371
- Conlon, J. and Schwardmann, P. (2026). AI sycophancy and decisions. https://arxiv.org/abs/2607.28133
- Dell'Acqua, F. et al. (2023). Navigating the jagged technological frontier. Harvard Business School Working Paper 24-013. Published in *Organization Science*, 37(2), 403–423 (2026). https://doi.org/10.1287/orsc.2025.21838
- Dratsch, T. et al. (2023). Automation bias in mammography. *Radiology*, 307(4). https://doi.org/10.1148/radiol.222176
- Dubois, M., Ududec, C., Summerfield, C. and Luettgau, L. (2026). Ask don't tell: reducing sycophancy in large language models. UK AI Security Institute. https://arxiv.org/abs/2602.23971
- Greubel, J., Guhling, H. and Herweg, F. (2026). AI persuasion and financial-decision making: Experimental evidence on dominated investment choices. CESifo Working Paper 12925. https://www.ifo.de/DocDL/cesifo1_wp12925.pdf
- Herdağdelen, A., Joren, H. and Tamkin, A. (2026). How AI agents shape experts' judgment calls. Anthropic. https://www.anthropic.com/research/agents-judgment-calls
- Mercier, H. and Sperber, D. (2017). *The Enigma of Reason: A New Theory of Human Understanding*. Allen Lane.
- Shaw, S. D. and Nave, G. (2026). Thinking, fast, slow, and artificial: How AI is reshaping human reasoning and the rise of cognitive surrender. Wharton School Research Paper, preprint. https://papers.ssrn.com/abstract=6097646
- Shen, J. H. and Tamkin, A. (2026). How AI assistance impacts the formation of coding skills. Anthropic. https://www.anthropic.com/research/AI-assistance-coding-skills
- Trouche, E., Johansson, P., Hall, L. and Mercier, H. (2016). The selective laziness of reasoning. *Cognitive Science*, 40(8), 2122–2136. https://doi.org/10.1111/cogs.12303
- Welsch, R. et al. (2026). Available but unclaimed: an empirical study of human–AI synergy. https://arxiv.org/abs/2609.16793
