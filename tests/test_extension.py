"""The browser extension must behave like the Python core: python3 -m tests.test_extension [--write]

--write regenerates extension/src/rules.ts from sententia/trigger.py. The JS checks need Node 22.18 or later,
which runs TypeScript directly, and are skipped without Node.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LOG = os.environ["SENTENTIA_LOG"] = os.path.join(tempfile.mkdtemp(), "log.jsonl")
from sententia import ledger, prompts, store, team, trigger  # noqa: E402
from tests.test_trigger import GATE, PASS, TAKES  # noqa: E402

EXT = Path(__file__).resolve().parent.parent / "extension"
RULES_TS = EXT / "src" / "rules.ts"
NODE_TIMEOUT_S = 30


def setup_module():
    os.environ["SENTENTIA_LOG"] = LOG


def _spec(pattern: re.Pattern) -> dict:
    flags = ("i" if pattern.flags & re.I else "") + ("m" if pattern.flags & re.M else "")
    return {"source": pattern.pattern, "flags": flags}


def rules_ts() -> str:
    rules = {
        "decision_cues": _spec(trigger.DECISION_CUES),
        "code_words": _spec(trigger.CODE_WORDS),
        "deferral": _spec(trigger.DEFERRAL),
        "min_prompt_words": trigger.MIN_PROMPT_WORDS,
        "min_take_words": trigger.MIN_TAKE_WORDS,
        "review_cues": _spec(trigger.REVIEW_CUES),
        "review_marker": trigger.REVIEW,
        "empty": {"title": prompts.EMPTY[0], "note": prompts.EMPTY[1]},
        "levels": {"min_finals": ledger.MIN_LEVEL_FINALS, "min_gated": ledger.MIN_LEVEL_GATED,
                   "firm_switch_pct": ledger.FIRM_SWITCH_PCT, "firm_skip_pct": ledger.FIRM_SKIP_PCT,
                   "light_decisions": ledger.LIGHT_DECISIONS, "light_switch_pct": ledger.LIGHT_SWITCH_PCT,
                   "light_thought_first_pct": ledger.LIGHT_THOUGHT_FIRST_PCT, "light_gap_s": ledger.LIGHT_GAP_S},
    }
    return ("// Generated from sententia/trigger.py by: python3 -m tests.test_extension --write\n"
            f"export const RULES = {json.dumps(rules, indent=2)};\n")


def _node(script: str, payload) -> dict:
    """Run a Node snippet with the extension core loaded and `input` bound to payload; returns its JSON output."""
    prelude = f"const JG = await import({json.dumps((EXT / 'src' / 'core.ts').as_uri())});\n"
    out = subprocess.run(["node", "--input-type=module", "-e", prelude + script], input=json.dumps(payload),
                         capture_output=True, text=True, timeout=NODE_TIMEOUT_S, check=True)
    return json.loads(out.stdout)


def test_rules_in_sync():
    stale = "extension/src/rules.ts is stale: python3 -m tests.test_extension --write"
    assert RULES_TS.read_text() == rules_ts(), stale


def test_trigger_parity():
    if not shutil.which("node"):
        return print("skipped: node not installed")
    prompts = GATE + PASS
    takes = [trigger.TAKE.search(p).group(1).strip() for p in TAKES if trigger.TAKE.search(p)]
    js = _node("const i = JSON.parse((await import('fs')).readFileSync(0, 'utf8'));"
               "console.log(JSON.stringify({calls: i.p.map(JG.isJudgementCall), weak: i.t.map(JG.isWeakTake)}));",
               {"p": prompts, "t": takes})
    assert js["calls"] == [trigger.is_judgement_call(p) for p in prompts]
    assert js["weak"] == [trigger.is_weak_take(t) for t in takes]


def test_stats_parity():
    if not shutil.which("node"):
        return print("skipped: node not installed")
    a = ledger.commit("t", "keep renting because rates will fall", confidence=80)
    ledger.record_ai(a, "", False)
    ledger.record_final(a, "switched")
    store.append({"event": "resolve", "id": a, "winner": "ai"})  # from an older log; both sides must ignore it
    b = ledger.commit("t", "buy the flat because rent keeps rising", confidence=65)
    ledger.record_ai(b, "", True)
    c = ledger.commit("t", "take the job because the team is strong")
    ledger.record_ai(c, "", False, judged_by="person")
    ledger.record_final(c, "partway")
    ledger.skip("browser")
    ledger.record_drill("d1", True, True, "my answer", "it ignores the base rate")
    ledger.record_drill("d2", False, False, "my answer", "")
    events = [json.loads(line) for line in store.path().read_text().splitlines()]
    js = _node("const e = JSON.parse((await import('fs')).readFileSync(0, 'utf8'));"
               "const s = JG.stats(e); console.log(JSON.stringify({s, level: JG.gateLevel(s), "
               "summary: JG.summary(e)}));", events)
    assert js["s"] == ledger.stats(), (js["s"], ledger.stats())
    assert js["level"] == ledger.gate_level()
    assert js["summary"] == team.summary(), "the browser's team summary must match sen summary"


def test_drill_file_checks():
    if not shutil.which("node"):
        return print("skipped: node not installed")
    good = (Path(__file__).resolve().parent.parent / "drills" / "statistics.json").read_text()
    bad = json.dumps([{"id": "x", "question": "q", "ai_answer": "a", "explanation": "e"}])  # no flawed
    js = _node("const i = JSON.parse((await import('fs')).readFileSync(0, 'utf8'));"
               "const tryParse = (t) => { try { return JG.parseDrills(t).length; } catch (e) { return e.message; } };"
               "console.log(JSON.stringify(i.map(tryParse)));", [good, bad, "[]", "nope"])
    assert js[0] == len(json.loads(good))
    assert all(isinstance(m, str) for m in js[1:]), js


if __name__ == "__main__":
    if "--write" in sys.argv:
        RULES_TS.write_text(rules_ts())
        print(f"wrote {RULES_TS}")
    test_rules_in_sync()
    test_trigger_parity()
    test_stats_parity()
    test_drill_file_checks()
    print("ok")
