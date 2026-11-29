"""Your record and your data: importing, deleting, clearing, misfires, the size limit, version and keys:
python3 -m tests.test_record (or pytest)."""
import io
import json
import os
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

from sententia import cli, ledger, prompts, report, store, trigger, welcome
from sententia.adapters import claude_code, proxy

GATED = "should I accept the job offer from the startup or stay where I am"


def fresh() -> Path:
    path = Path(tempfile.mkdtemp()) / "log.jsonl"
    os.environ["SENTENTIA_LOG"] = str(path)
    return path


def setup_module():
    fresh()


def test_import_merges_in_time_order_once():
    fresh()
    mine = ledger.commit("which flat should we rent", "the cheaper one, because of the commute")
    browser = Path(tempfile.mkdtemp()) / "sententia-log.jsonl"
    early = {"event": "commit", "id": "b1", "ts": 1.0, "task": "t", "take": "keep it, because it is paid off"}
    lines = [json.dumps(early), json.dumps({"event": "resolve", "id": "b1", "ts": 2.0, "winner": "me"}),
             "not json", json.dumps({"event": "commit", "id": "bad", "ts": 3.0, "confidence": 500})]
    browser.write_text("\n".join(lines) + "\n")
    assert store.merge(browser) == 2, "the unreadable line and the out-of-range confidence are skipped"
    assert store.merge(browser) == 0, "importing the same file twice adds nothing"
    assert [e["id"] for e in store.events()] == ["b1", "b1", mine]
    assert "winner" not in store.records()["b1"] and "bad" not in store.records(), "older outcomes are ignored"


def test_delete_hides_a_decision_and_needs_a_real_id():
    fresh()
    keep = ledger.commit("which flat should we rent", "the cheaper one, because of the commute")
    gone = ledger.commit("should I sell the car", "keep it, because it is paid off")
    ledger.delete(gone)
    assert list(store.records()) == [keep] and ledger.stats()["decisions"] == 1
    try:
        ledger.delete("nope")
        raise AssertionError("should have refused")
    except KeyError:
        pass


def test_clear_removes_the_record_and_reports_but_keeps_the_off_switch():
    path = fresh()
    ledger.commit("which flat should we rent", "the cheaper one, because of the commute")
    (path.with_name("report.html")).write_text("x")
    store.set_enabled(False)
    with redirect_stdout(io.StringIO()):
        cli.main(["clear", "--yes"])
    assert not path.exists() and not path.with_name("report.html").exists()
    assert not store.enabled(), "the off switch is a setting, not part of the record"
    store.set_enabled(True)


def test_wrong_is_logged_as_a_misfire_not_a_skip():
    fresh()
    session = "w1"
    assert claude_code.decide({"prompt": GATED, "session_id": session})["decision"] == "block"
    out = claude_code.decide({"prompt": "wrong", "session_id": session})
    assert "isn't a judgement call" in out["hookSpecificOutput"]["additionalContext"]
    assert trigger.check(GATED + " " + trigger.WRONG) == ("wrong", None)
    assert proxy.gate({"messages": [{"role": "user", "content": GATED + " !wrong"}]})[0] == "pass"
    s = ledger.stats()
    assert s["misfires"] == 2 and s["skipped"] == 0 and s["thought_first_pct"] is None


def test_log_is_trimmed_to_its_newest_events():
    path = fresh()
    limit = store.MAX_LOG_BYTES
    store.MAX_LOG_BYTES = 4000
    try:
        ids = [ledger.commit(f"question {i} about which option", "the first, because it is cheaper") for i in range(60)]
    finally:
        store.MAX_LOG_BYTES = limit
    assert path.stat().st_size <= 4000 and ids[-1] in store.records() and ids[0] not in store.records()
    if os.name == "posix":
        assert path.stat().st_mode & 0o777 == 0o600, "the log is readable by its owner only"


def test_a_decision_whose_view_was_trimmed_is_not_counted():
    path = fresh()
    path.write_text(json.dumps({"event": "ai", "id": "gone", "ts": 1.0, "agrees": False}) + "\n"
                    + json.dumps({"event": "final", "id": "gone", "ts": 2.0, "final": "switched"}) + "\n")
    assert store.records() == {} and ledger.stats()["decisions"] == 0


def test_version_and_windows_keys():
    out = io.StringIO()
    with redirect_stdout(out):
        cli.main(["version"])
    assert out.getvalue().startswith("sententia-ai ")
    assert welcome.KEYS["\xe0H"] == welcome.UP and welcome.KEYS["\x00P"] == welcome.DOWN
    assert "import <file>" in welcome.commands(False) and "wrong" in welcome.commands(False)


def test_empty_record_says_so_everywhere():
    fresh()
    out = io.StringIO()
    with redirect_stdout(out):
        cli.main(["stats"])
    assert prompts.EMPTY[0] in out.getvalue() and "–" not in out.getvalue()
    html = report.render()
    assert prompts.EMPTY[0] in html and "tile" not in html.split("<main>")[1]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
