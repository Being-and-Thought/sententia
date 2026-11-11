"""One runnable check: python3 -m tests.test_gate (or pytest)."""
import os
import tempfile

LOG = os.environ["JUDGEMENT_GATE_LOG"] = os.path.join(tempfile.mkdtemp(), "log.jsonl")
import json  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

from judgement_gate import check, cli, commit, ledger, record_ai, report, resolve, stats, store, strip_markers  # noqa: E402
from judgement_gate.adapters import claude_code  # noqa: E402
from judgement_gate import welcome  # noqa: E402


def setup_module():  # pytest imports every test file first; give each its own log
    os.environ["JUDGEMENT_GATE_LOG"] = LOG


def test_gate():
    assert check("fix the typo") == ("skip", None)
    assert check("which fund should I choose for my ISA given my risk appetite")[0] == "needs_take"
    assert check("which fund should I choose for my ISA !skip") == ("skip", None)
    p = "which fund should I choose?\ntake: the tracker, because it has the lowest fee"
    assert check(p) == ("has_take", "the tracker, because it has the lowest fee")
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
        ts = 1_790_000_000 + i * week
        store.append({"event": "commit", "id": f"r{i}", "ts": ts, "task": "t", "take": "<script>x</script>"})
        store.append({"event": "ai", "id": f"r{i}", "ai_answer": "a", "agrees": agrees})
    pts = report.weekly_agreement(list(store.records().values()))
    assert [p[1] for p in pts[:3]] == [0.0, 100.0, 100.0], pts
    html = report.render()
    assert "<script>x" not in html and "&lt;script&gt;" in html and "<polyline" in html


def test_hook_and_reminders():
    gated = "should I accept the job offer from the startup or stay where I am"
    assert claude_code.decide({"prompt": gated, "session_id": "s1"})["decision"] == "block"
    assert "isn't a take" in claude_code.decide({"prompt": gated + "\ntake: not sure", "session_id": "s1"})["reason"]
    take = "\ntake: stay, the startup has six months of runway"
    out = claude_code.decide({"prompt": gated + take, "session_id": "s1"})
    assert "six months" in out["hookSpecificOutput"]["additionalContext"]
    follow_up = "should I accept if they match my current salary though"
    assert claude_code.decide({"prompt": follow_up, "session_id": "s1"}) is None  # same session, just committed
    assert claude_code.decide({"prompt": follow_up, "session_id": "s2"})["decision"] == "block"
    assert claude_code.decide({"prompt": 42}) is None

    store.append({"event": "commit", "id": "old1", "ts": time.time() - 30 * 86400, "task": "t", "take": "x"})
    assert "old1" in ledger.overdue()
    assert "old1" in claude_code.decide({"prompt": gated, "session_id": "s3"})["reason"]
    assert "old1" in claude_code.decide({"hook_event_name": "SessionStart"})["systemMessage"]
    resolve("old1", "ai")
    assert "old1" not in ledger.overdue()
    assert "old1" not in (claude_code.decide({"hook_event_name": "SessionStart"}) or {}).get("systemMessage", "")


def test_confidence_final_and_calibration():
    from judgement_gate.trigger import split_confidence
    assert split_confidence("the tracker because fees are low (70%)") == ("the tracker because fees are low", 70)
    assert split_confidence("fees are 0.2% lower on the tracker") == ("fees are 0.2% lower on the tracker", None)
    assert split_confidence("go (150%)") == ("go (150%)", None)
    assert check("which fund?\ntake: tracker (90%)")[0] == "weak_take"  # confidence doesn't count as words

    a = commit("t", "x", confidence=90)
    record_ai(a, "no", agrees=False)
    ledger.record_final(a, "switched")
    resolve(a, "ai")
    b = commit("t", "y", confidence=85)
    resolve(b, "me")
    s = stats()
    assert s["switched_after_disagreeing_pct"] == 100.0 and s["finals_after_disagreeing"] == 1
    top = s["calibration"][-1]
    assert top == {"band": "80-100%", "n": 2, "right_pct": 50.0, "enough": False}, top
    assert s["brier"] == round((0.9 ** 2 + 0.15 ** 2) / 2, 3) and s["brier_n"] == 2
    for bad in (lambda: ledger.record_final(a, "maybe"), lambda: commit("t", "z", confidence=101)):
        try:
            bad()
            raise AssertionError("should have raised")
        except ValueError:
            pass


def test_on_off_and_learn():
    gated = "should I accept the job offer from the startup or stay where I am"
    store.set_enabled(False)
    assert claude_code.decide({"prompt": gated}) is None
    store.set_enabled(True)
    assert claude_code.decide({"prompt": gated})["decision"] == "block"
    learn = claude_code.decide({"prompt": gated + " !learn"})
    assert "three short questions" in learn["hookSpecificOutput"]["additionalContext"]
    take = "\ntake: stay, because the startup only has six months of runway (80%)"
    did = claude_code.decide({"prompt": gated + take})["hookSpecificOutput"]["additionalContext"].split("id ")[1][:8]
    assert store.records()[did]["confidence"] == 80 and "(80%)" not in store.records()[did]["take"]


def test_cli_errors_are_readable():
    for argv in (["resolve", "nope", "me"], ["final", "nope", "kept"]):
        try:
            cli.main(argv)
            raise AssertionError("should have exited")
        except SystemExit as e:
            assert str(e.code).startswith("judgement-gate: no decision"), e.code


def test_corrupt_line_skipped():
    with store.path().open("a") as f:
        f.write('{"event": "commit", "id": "half\n[1,2]\n')
    assert "old1" in store.records()  # earlier records still readable


def test_install_hook():
    path = Path(tempfile.mkdtemp()) / "settings.json"
    path.write_text(json.dumps({"model": "opus", "hooks": {"Stop": [{"hooks": []}]}}))
    assert cli.install_hook(path) is True and cli.install_hook(path) is False
    s = json.loads(path.read_text())
    assert s["model"] == "opus" and "Stop" in s["hooks"] and len(s["hooks"]["UserPromptSubmit"]) == 1
    assert len(s["hooks"]["SessionStart"]) == 1 and s["hooks"]["Stop"][-1]["hooks"][0]["command"] == cli.HOOK_COMMAND
    assert path.with_suffix(".json.bak").exists()
    text = welcome.message(path, True, cli.HOOK_EVENTS, color=False)
    assert "Added the Claude Code hooks" in text and "Stop" in text and "\033" not in text
    assert "\033[" in welcome.message(path, False, cli.HOOK_EVENTS, color=True)


if __name__ == "__main__":
    test_gate()
    test_report()
    test_hook_and_reminders()
    test_confidence_final_and_calibration()
    test_on_off_and_learn()
    test_cli_errors_are_readable()
    test_corrupt_line_skipped()
    test_install_hook()
    print("ok")
