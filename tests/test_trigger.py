"""Labelled prompts for the trigger heuristic: python3 -m tests.test_trigger"""
from sententia.trigger import check

GATE = [
    "Is it worth buying a house in Leeds right now with rates where they are?",
    "Leeds house now or keep renting another 2 years",
    "should I accept the job offer from the startup or stay where I am",
    "which fund should I choose for my ISA given my risk appetite",
    "should we migrate our whole stack to Postgres this quarter",
    "would you recommend hiring a contractor or a full-time designer",
    "what are the pros and cons of moving to Lisbon for a year",
    "Is it better to pay off my mortgage early or invest the money",
    "which candidate should we hire for the head of sales role",
    "should I quit my PhD and take the industry job",
    "help me decide whether to sell my shares in the company now",
    "which offer is better, the one in London or the remote one",
]
PASS = [
    "fix the typo",
    "which file has the auth bug in it do you think",
    "can you explain why this test is failing on CI",
    "what is the best way to rename this variable everywhere",
    "plan out the migration steps for the users table please",
    "should I use a dict or a list for this lookup table here",
    "should we refactor this function into two smaller ones",
    "why is the build failing after the last commit",
    "summarise this article about interest rates for me",
    "write a cover letter for the job offer at the startup",
    "what does the `--force` flag do in git push",
    "translate this paragraph into French please",
    "how do I keep the header fixed or sticky in CSS",
    "okay and should be an easy way to pull up definitions. i dont know what attack or take mean",
]
TAKES = {
    "Which fund?\ntake: the global tracker, because the fees are lowest": "has_take",
    "Which fund?\ntake: tracker": "weak_take",
    "Which fund?\ntake: honestly not sure, whatever you think is best": "weak_take",
    "Which fund?\ntake: I don't know which is better here": "weak_take",
    "should I accept the job offer from the startup or stay !skip": "skip",
}


def test_trigger():
    wrong = [p for p in GATE if check(p)[0] != "needs_take"] + [p for p in PASS if check(p)[0] != "skip"]
    assert not wrong, wrong
    for prompt, want in TAKES.items():
        assert check(prompt)[0] == want, (prompt, check(prompt))



def test_long_blank_input_is_quick():
    """A long run of blank lines or spaces once took minutes to scan; it must stay quick."""
    import time
    from sententia.trigger import has_marker, split_confidence, strip_markers
    for s in ("\n" * 200_000 + "x", "take:" + " " * 200_000, " " * 200_000 + "(x"):
        start = time.perf_counter()
        check(s), has_marker(s), strip_markers(s), split_confidence(s)
        assert time.perf_counter() - start < 2, "the take and confidence patterns must not backtrack"


if __name__ == "__main__":
    test_trigger()
    test_long_blank_input_is_quick()
    print("ok")
