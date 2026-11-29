"""The review step, adaptive gate, partway finals, skips, independent judge, drills and team view:
python3 -m tests.test_direction (or pytest)."""
import json
import os
import tempfile
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

from sententia import cli, drill, judge, ledger, report, store, team, trigger
from sententia.adapters import claude_code, proxy
from tests.test_proxy import FakeModel, _ask, _start, seen
from tests.test_record import fresh

GATED = "should I accept the job offer from the startup or stay where I am"
TAKE = "\ntake: stay, because the startup only has six months of runway"


def setup_module():
    fresh()


def _decision(final=None, agrees=False, confidence=None, created=None):
    did = ledger.commit("t", "a take of several words", confidence=confidence)
    if created is not None:  # backdate by rewriting the commit's timestamp
        lines = store.path().read_text().splitlines()
        e = json.loads(lines[-1])
        e["ts"] = created
        store.path().write_text("\n".join([*lines[:-1], json.dumps(e)]) + "\n")
    ledger.record_ai(did, "", agrees)
    if final:
        ledger.record_final(did, final)
    return did


def test_review_step():
    fresh()
    draft = "about to publish my piece on clinic wait times, can you tidy the intro"
    assert trigger.check(draft) == ("needs_attack", None)
    assert trigger.check("before I submit this PR can you fix the failing test")[0] == "skip"  # code isn't reviewed
    assert claude_code.decide({"prompt": draft})["reason"].startswith("Sententia: before this goes out")
    assert "isn't an objection" in claude_code.decide({"prompt": draft + "\nattack: not sure"})["reason"]
    attack = "\nattack: the sample of forty patients is too small for the claim"
    context = claude_code.decide({"prompt": draft + attack})["hookSpecificOutput"]["additionalContext"]
    assert "critical reader who wants it to fail" in context and "forty patients" in context
    assert trigger.strip_markers("!review my draft" + attack) == "my draft"
    assert store.records() == {}, "a review is not a decision"


def test_review_through_proxy_hides_the_objection():
    fresh()
    port = _start(proxy.serve(f"http://127.0.0.1:{_start(ThreadingHTTPServer(('127.0.0.1', 0), FakeModel))}", 0))
    assert "attack:" in _ask(port, "!review my report on wait times")
    seen.clear()
    _ask(port, "!review my report on wait times\nattack: the sample is too small to support the claim")
    sent = json.dumps(seen[-1][1])
    assert "sample is too small" not in sent and "cannot see it" in sent


def test_reply_with_just_a_take():
    fresh()
    assert claude_code.decide({"prompt": GATED, "session_id": "h1"})["decision"] == "block"
    assert claude_code.decide({"prompt": "take: not sure", "session_id": "h1"})["decision"] == "block"
    out = claude_code.decide({"prompt": TAKE.strip(), "session_id": "h1"})
    context = out["hookSpecificOutput"]["additionalContext"]
    assert GATED in context and "six months of runway" in context
    (r,) = store.records().values()
    assert GATED in r["task"]
    assert claude_code.decide({"prompt": TAKE.strip(), "session_id": "h2"})["hookSpecificOutput"], "no held question"
    assert GATED not in json.dumps(claude_code.decide({"prompt": TAKE.strip(), "session_id": "h1"})), "used once"


def test_one_word_replies_after_a_block():
    fresh()
    claude_code.decide({"prompt": GATED, "session_id": "w1"})
    help_ = claude_code.decide({"prompt": "help", "session_id": "w1"})
    assert help_["decision"] == "block" and "attack" in help_["reason"] and "take" in help_["reason"]
    skipped = claude_code.decide({"prompt": "skip", "session_id": "w1"})["hookSpecificOutput"]["additionalContext"]
    assert GATED in skipped and ledger.stats()["skipped"] == 1
    assert claude_code.decide({"prompt": "help", "session_id": "w1"}) is None, "no held question, so help is normal"
    claude_code.decide({"prompt": GATED, "session_id": "w1"})
    claude_code.decide({"prompt": "off", "session_id": "w1"})
    assert not store.enabled()
    store.set_enabled(True)
    assert "reply with one word: skip" in claude_code.decide({"prompt": GATED})["reason"]


def test_partway_and_skips():
    fresh()
    _decision(final="partway")
    _decision(final="switched")
    assert claude_code.decide({"prompt": GATED + " !skip"}) is None
    s = ledger.stats()
    assert s["partway_after_disagreeing_pct"] == 50.0 and s["switched_after_disagreeing_pct"] == 50.0
    assert s["skipped"] == 1 and s["decisions"] == 2


def test_firm_gate_asks_for_confidence():
    fresh()
    for _ in range(ledger.MIN_LEVEL_FINALS):
        _decision(final="switched")
    assert ledger.gate_level() == "firm"
    assert "how sure you are" in claude_code.decide({"prompt": GATED + TAKE})["reason"]
    assert "additionalContext" in claude_code.decide({"prompt": GATED + TAKE + " (70%)"})["hookSpecificOutput"]


def test_skipping_often_makes_the_gate_firm():
    fresh()
    _decision(final="kept")
    for _ in range(ledger.MIN_LEVEL_GATED):
        ledger.skip("browser")
    assert ledger.gate_level() == "firm"


def test_light_gate_steps_back_once_a_day():
    fresh()
    old = time.time() - 3 * 86400
    for i in range(ledger.LIGHT_DECISIONS):  # a long record, with every disagreement met by keeping or moving partway
        _decision(final="kept" if i % 2 else "partway", created=old)
    assert ledger.gate_level() == "light"
    assert claude_code.decide({"prompt": GATED})["decision"] == "block", "no view given today yet"
    ledger.commit("t", "a take of several words")
    assert claude_code.decide({"prompt": GATED}) is None


def test_independent_judge_and_stop_hook():
    fresh()
    port = _start(ThreadingHTTPServer(("127.0.0.1", 0), FakeModel))
    os.environ.update(SENTENTIA_JUDGE_URL="http://example.com/v1", SENTENTIA_JUDGE_MODEL="j")
    assert judge.config() is None, "a key must never go over plain http to a remote host"
    os.environ["SENTENTIA_JUDGE_URL"] = "http://localhost.example.com/v1"
    assert judge.config() is None, "a host that only starts with localhost is remote"
    os.environ["SENTENTIA_JUDGE_URL"] = f"http://127.0.0.1:{port}/v1"
    try:
        assert judge.agrees("stay", "Pick the active fund.") is False
        claude_code.decide({"prompt": GATED + TAKE, "session_id": "s9"})
        claude_code.decide({"hook_event_name": "Stop", "session_id": "s9", "last_assistant_message": "Take the job."})
        (r,) = store.records().values()
        assert r["agrees"] is False and r["judged_by"] == "judge" and r["ai_answer"] == "Take the job."
        assert ledger.stats()["independently_judged"] == 1
    finally:
        os.environ.pop("SENTENTIA_JUDGE_URL")
        os.environ.pop("SENTENTIA_JUDGE_MODEL")
    assert claude_code.decide({"hook_event_name": "Stop", "session_id": "s9"}) is None


def test_last_answer_from_transcript():
    path = Path(tempfile.mkdtemp()) / "t.jsonl"
    lines = [
        {"type": "user", "message": {"role": "user", "content": "first question"}},
        {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "old answer"}]}},
        {"type": "user", "message": {"role": "user", "content": "second question"}},
        {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "Part one."}]}},
        {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "content": "x"}]}},
        {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "Part two."}]}},
    ]
    path.write_text("\n".join(json.dumps(x) for x in lines) + "\nnot json\n")
    assert claude_code.last_answer(str(path)) == "Part one.\nPart two."
    assert claude_code.last_answer("/no/such/file") == "" and claude_code.last_answer(None) == ""


def test_drills():
    fresh()
    cases = drill.load(Path(__file__).resolve().parent.parent / "drills" / "statistics.json")
    assert any(c["flawed"] for c in cases) and not all(c["flawed"] for c in cases)
    replies = []
    for c in cases:  # catch every planted mistake, and wrongly flag the first sound answer
        flag = c["flawed"] or c is next(x for x in cases if not x["flawed"])
        replies += ["my own answer", "y" if flag else "n"] + (["it is wrong"] if flag else [])
    answers = iter(replies)
    tally = drill.run(cases, ask=lambda _: next(answers), say=lambda _: None)
    assert tally["caught"] == tally["flawed"] and tally["false_alarms"] == 1
    d = ledger.stats()["drills"]
    assert d["caught_pct"] == 100.0 and d["false_alarm_pct"] == round(100 / (len(cases) - tally["flawed"]), 1)
    assert "Error drills" in report.render()
    bad = Path(tempfile.mkdtemp()) / "bad.json"
    bad.write_text(json.dumps([{"id": "x", "question": "q", "ai_answer": "a", "flawed": "yes", "explanation": "e"}]))
    try:
        drill.load(bad)
        raise AssertionError("should have raised")
    except ValueError as e:
        assert "case 1" in str(e)


def test_team_summary_and_report():
    fresh()
    _decision(final="switched", confidence=80)
    ledger.skip("browser")
    ledger.record_drill("c1", True, True, "secret take text", "secret objection")
    out = Path(tempfile.mkdtemp()) / "me.json"
    cli.main(["summary", str(out)])
    text = out.read_text()
    assert "secret" not in text and "a take of several words" not in text
    summaries = team.load([out] * team.MIN_GROUP)
    try:
        team.combine(summaries[:-1])
        raise AssertionError("should have refused a small group")
    except ValueError as e:
        assert "at least" in str(e)
    months = team.combine(summaries)
    f = team.figures(team.total(months))
    assert f["decisions"] == team.MIN_GROUP and f["switched_pct"] == 100.0 and f["caught_pct"] == 100.0
    assert f["skip_pct"] == 50.0
    html = report.render_team(months, team.MIN_GROUP)
    assert "Article 14" in html and "Planted mistakes caught" in html
    mine = json.loads(text)
    assert team.PERSON.fullmatch(mine["person"]) and team.export()["person"] == mine["person"], "one id per record"
    _decision(final="kept")
    newer, others = team.export(), [{**s, "person": f"{n:032x}"} for n, s in enumerate(summaries[1:])]
    kept = team.one_per_person([mine, newer, *others])
    assert len(kept) == team.MIN_GROUP and newer in kept and mine not in kept, "a newer summary replaces the older"
    bad = Path(tempfile.mkdtemp()) / "bad.json"
    bad.write_text(json.dumps({"sententia_summary": 1, "months": {"2026-11": {"decisions": -1}}}))
    try:
        team.load([bad])
        raise AssertionError("should have rejected a bad summary")
    except ValueError:
        pass


def test_tampered_log_and_summary_are_harmless():
    path = fresh()
    path.write_text(json.dumps({"event": "commit", "id": "<script>x</script>", "ts": 1, "take": "<b>t</b>",
                                "confidence": "<i>", "final": "odd", "agrees": "odd"}) + "\n")
    html = report.render()
    assert "<script>x" not in html and "<b>t</b>" not in html and "<i>" not in html
    bad = Path(tempfile.mkdtemp()) / "bad.json"
    months = {"<scrip": dict.fromkeys(team.COUNTS, 0)}
    bad.write_text(json.dumps({"sententia_summary": 1, "months": months}))
    try:
        team.load([bad])
        raise AssertionError("should have rejected a bad month")
    except ValueError:
        pass
    ok = dict.fromkeys(team.COUNTS, 0)
    for month in ({**ok, "decisions": float("inf")}, {**ok, "agreed": 5}, {**ok, "decisions": 2.5}):
        bad.write_text(json.dumps({"sententia_summary": 1, "months": {"2026-11": month}}))
        try:
            team.load([bad])
            raise AssertionError(f"should have rejected {month}")
        except ValueError:
            pass
    drills = Path(tempfile.mkdtemp()) / "drills.json"
    case = {"id": "c1", "question": "q\x1b]52;c;aGk=\x07?", "ai_answer": "a", "flawed": True, "explanation": "e"}
    drills.write_text(json.dumps([case]))
    assert drill.load(drills)[0]["question"] == "q]52;c;aGk=?", "terminal control characters are removed"


def test_report_marks_self_judged_and_partway():
    fresh()
    _decision(final="partway")
    html = report.render()
    assert "Moved partway" in html and "marked by the AI itself" in html


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
