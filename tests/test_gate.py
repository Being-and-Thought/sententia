"""One runnable check: python3 -m tests.test_gate (or pytest)."""
import os
import tempfile

LOG = os.environ["SENTENTIA_LOG"] = os.path.join(tempfile.mkdtemp(), "log.jsonl")
import io  # noqa: E402
from contextlib import redirect_stdout  # noqa: E402
import json  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

from sententia import cli, ledger, report, store  # noqa: E402
from sententia.ledger import commit, record_ai, stats  # noqa: E402
from sententia.trigger import check, strip_markers  # noqa: E402
from sententia.adapters import claude_code  # noqa: E402
from sententia import welcome  # noqa: E402


def setup_module():  # pytest imports every test file first; give each its own log
    os.environ["SENTENTIA_LOG"] = LOG


def test_gate():
    assert check("fix the typo") == ("skip", None)
    assert check("which fund should I choose for my ISA given my risk appetite")[0] == "needs_take"
    assert check("which fund should I choose for my ISA !skip") == ("skip", None)
    p = "which fund should I choose?\ntake: the tracker, because it has the lowest fee"
    assert check(p) == ("has_take", "the tracker, because it has the lowest fee")
    assert strip_markers(p + " !other") == "which fund should I choose?"

    a = commit("fund choice", "tracker")
    record_ai(a, "AI picked the active fund", agrees=False)
    b = commit("pricing", "raise prices")
    record_ai(b, "AI agreed", agrees=True)

    s = stats()
    assert s["decisions"] == 2 and s["agreed_with_ai_pct"] == 50.0

    for bad in (lambda: ledger.record_final("nope", "kept"), lambda: commit("x", " ")):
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


def test_hook_gates_and_lets_follow_ups_through():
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

    assert claude_code.decide({"hook_event_name": "SessionStart"}) is None


def test_confidence_and_final():
    from sententia.trigger import split_confidence
    assert split_confidence("the tracker because fees are low (70%)") == ("the tracker because fees are low", 70)
    assert split_confidence("fees are 0.2% lower on the tracker") == ("fees are 0.2% lower on the tracker", None)
    assert split_confidence("go (150%)") == ("go (150%)", None)
    assert check("which fund?\ntake: tracker (90%)")[0] == "weak_take"  # confidence doesn't count as words

    a = commit("t", "x", confidence=90)
    record_ai(a, "no", agrees=False)
    ledger.record_final(a, "switched")
    s = stats()
    assert s["switched_after_disagreeing_pct"] == 100.0 and s["finals_after_disagreeing"] == 1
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
    for argv in (["delete", "nope"], ["final", "nope", "kept"]):
        try:
            cli.main(argv)
            raise AssertionError("should have exited")
        except SystemExit as e:
            assert "No decision" in str(e.code), e.code


def test_help_and_uninstall():
    assert "uninstall" in welcome.commands(color=False) and "take: ..." in welcome.commands(color=False)
    path = Path(tempfile.mkdtemp()) / "settings.json"
    mine = {"type": "command", "command": "my-own-hook"}
    path.write_text(json.dumps({"hooks": {"Stop": [{"hooks": [mine]}]}}))
    cli.install_hook(path)
    s = json.loads(path.read_text())
    s["hooks"]["Stop"][0]["hooks"].append({"type": "command", "command": cli.HOOK_COMMAND})  # shares a group
    path.write_text(json.dumps(s))
    assert cli.uninstall_hook(path) is True and cli.uninstall_hook(path) is False
    assert json.loads(path.read_text())["hooks"] == {"Stop": [{"hooks": [mine]}]}
    try:
        cli.main(["nonsense"])
        raise AssertionError("should have exited")
    except SystemExit as e:
        assert "isn't a command" in str(e.code)


def test_home_records_final_choices_with_one_key():
    from sententia import home
    before = os.environ["SENTENTIA_LOG"]
    os.environ["SENTENTIA_LOG"] = str(Path(tempfile.mkdtemp()) / "log.jsonl")
    try:
        _home_flow(home)
    finally:
        os.environ["SENTENTIA_LOG"] = before


def _home_flow(home):
    first = commit("should I take the offer or stay", "stay, because the runway is short")
    second = commit("should I sell the car or keep it", "keep it, because it is paid off")
    third = commit("which flat should we rent", "the cheaper one, because of the commute")
    for did in (first, second, third):
        record_ai(did, "", agrees=False)
    commit("should I learn Spanish or Italian", "Spanish, because I travel there")  # no answer yet, so not listed
    keys = iter(["a", "x", "k", "l", home.welcome.QUIT])  # note answers, a wrong key, kept, later, then quit
    out = io.StringIO()
    home.run(out, read_key=lambda: next(keys))
    assert store.records()[first]["final"] == "kept" and "final" not in store.records()[second]
    assert "Noted 1 answer" in out.getvalue() and "Should I take the offer" in out.getvalue()
    assert out.getvalue().index("your own view first 4 times") < out.getvalue().index("Should I take the offer")
    assert len(home.waiting()) == 2


def test_corrupt_line_skipped():
    store.append({"event": "commit", "id": "old1", "ts": time.time() - 30 * 86400, "task": "t", "take": "x"})
    with store.path().open("a") as f:
        f.write('{"event": "commit", "id": "half\n[1,2]\n')
        f.write(json.dumps({"event": "commit", "id": "far", "ts": 1e20, "take": "x"}) + "\n")
    assert "old1" in store.records() and "far" not in store.records()  # earlier records still readable


def test_install_hook():
    path = Path(tempfile.mkdtemp()) / "settings.json"
    old = [{"hooks": [{"type": "command", "command": cli.HOOK_COMMAND}]}]  # from when it also ran on SessionStart
    path.write_text(json.dumps({"model": "opus", "hooks": {"Stop": [{"hooks": []}], "SessionStart": old}}))
    assert cli.install_hook(path) is True and cli.install_hook(path) is False
    s = json.loads(path.read_text())
    assert s["model"] == "opus" and "Stop" in s["hooks"] and len(s["hooks"]["UserPromptSubmit"]) == 1
    assert "SessionStart" not in s["hooks"] and s["hooks"]["Stop"][-1]["hooks"][0]["command"] == cli.HOOK_COMMAND
    assert path.with_suffix(".json.bak").exists()
    assert "Turned on" in welcome.message(path, True)


def test_interactive_install():
    out, installed = io.StringIO(), []
    keys = iter([welcome.DOWN, welcome.DOWN, welcome.UP, welcome.ENTER])  # ends on "only in this folder"
    takes = iter(["not sure", "stay, because the startup only has six months of runway"])
    welcome.interactive(Path("/g"), Path("/p"), lambda p: installed.append(p) or True, out,
                        read_key=lambda: next(keys), ask=lambda _: next(takes))
    text = out.getvalue()
    assert installed == [Path("/p")] and "Turned on" in text and "saved in /p" in text
    assert "main reason" in text and "take:" in text
    out, installed = io.StringIO(), []
    welcome.interactive(Path("/g"), Path("/p"), installed.append, out, read_key=lambda: welcome.QUIT, ask=input)
    assert installed == [] and "Nothing was changed" in out.getvalue()
    real, welcome.read_key = welcome.read_key, lambda: welcome.QUIT  # sen install with no keys passed in
    real_interactive, cli._interactive = cli._interactive, lambda: True
    try:
        with redirect_stdout(io.StringIO()):
            cli.main(["install"])
    finally:
        welcome.read_key, cli._interactive = real, real_interactive


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
    print("ok")
