"""One runnable check: python3 -m tests.test_gate (or pytest)."""
import os
import tempfile

os.environ["JUDGEMENT_GATE_LOG"] = os.path.join(tempfile.mkdtemp(), "log.jsonl")
from judgement_gate import check, commit, record_ai, report, resolve, stats, store, strip_markers  # noqa: E402


def test_gate():
    assert check("fix the typo") == ("skip", None)
    assert check("which fund should I choose for my ISA given my risk appetite")[0] == "needs_take"
    assert check("which fund should I choose for my ISA !skip") == ("skip", None)
    p = "which fund should I choose?\ntake: the tracker, lowest fee"
    assert check(p) == ("has_take", "the tracker, lowest fee")
    assert strip_markers(p + " !other") == "which fund should I choose?"

    a = commit("fund choice", "tracker")
    record_ai(a, "AI picked the active fund", agrees=False)
    resolve(a, "me")
    b = commit("pricing", "raise prices")
    record_ai(b, "AI agreed", agrees=True)

    s = stats()
    assert s["decisions"] == 2 and s["agreed_with_ai_pct"] == 50.0
    assert s["you_right_when_disagreeing_pct"] == 100.0 and s["unresolved"] == [b]

    for bad in (lambda: resolve(a, "maybe"), lambda: resolve("nope", "me"), lambda: commit("x", " ")):
        try:
            bad()
            raise AssertionError("should have raised")
        except (ValueError, KeyError):
            pass


def test_report():
    week = 7 * 24 * 3600
    for i, agrees in enumerate((False, True, True)):  # three decisions across three weeks
        store.append({"event": "commit", "id": f"r{i}", "ts": 1_790_000_000 + i * week, "task": "t", "take": "<script>x</script>"})
        store.append({"event": "ai", "id": f"r{i}", "ai_answer": "a", "agrees": agrees})
    pts = report.weekly_agreement(list(store.records().values()))
    assert [p[1] for p in pts[:3]] == [0.0, 100.0, 100.0], pts
    html = report.render()
    assert "<script>x" not in html and "&lt;script&gt;" in html and "<polyline" in html


if __name__ == "__main__":
    test_gate()
    test_report()
    print("ok")
