"""The browser extension must behave like the Python core: python3 -m tests.test_extension [--write]

--write regenerates extension/rules.js from judgement_gate/trigger.py. The JS checks need Node and are skipped
without it.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LOG = os.environ["JUDGEMENT_GATE_LOG"] = os.path.join(tempfile.mkdtemp(), "log.jsonl")
from judgement_gate import ledger, store, trigger  # noqa: E402
from tests.test_trigger import GATE, PASS, TAKES  # noqa: E402

EXT = Path(__file__).resolve().parent.parent / "extension"
RULES_JS = EXT / "rules.js"
NODE_TIMEOUT_S = 30


def setup_module():
    os.environ["JUDGEMENT_GATE_LOG"] = LOG


def _spec(pattern: re.Pattern) -> dict:
    flags = ("i" if pattern.flags & re.I else "") + ("m" if pattern.flags & re.M else "")
    return {"source": pattern.pattern, "flags": flags}


def rules_js() -> str:
    rules = {
        "decision_cues": _spec(trigger.DECISION_CUES),
        "code_words": _spec(trigger.CODE_WORDS),
        "deferral": _spec(trigger.DEFERRAL),
        "min_prompt_words": trigger.MIN_PROMPT_WORDS,
        "min_take_words": trigger.MIN_TAKE_WORDS,
        "review_cues": _spec(trigger.REVIEW_CUES),
        "review_marker": trigger.REVIEW,
        "min_band_cases": ledger.MIN_BAND_CASES,
        "levels": {"min_finals": ledger.MIN_LEVEL_FINALS, "min_scored": ledger.MIN_LEVEL_SCORED,
                   "firm_switch_pct": ledger.FIRM_SWITCH_PCT, "firm_brier": ledger.FIRM_BRIER,
                   "light_brier": ledger.LIGHT_BRIER, "light_gap_s": ledger.LIGHT_GAP_S},
    }
    return ("// Generated from judgement_gate/trigger.py by: python3 -m tests.test_extension --write\n"
            f"globalThis.JG_RULES = {json.dumps(rules, indent=2)};\n")


def _node(script: str, payload) -> dict:
    """Run a Node snippet with the extension core loaded and `input` bound to payload; returns its JSON output."""
    prelude = f"require({json.dumps(str(RULES_JS))}); const JG = require({json.dumps(str(EXT / 'core.js'))});\n"
    out = subprocess.run(["node", "-e", prelude + script], input=json.dumps(payload), capture_output=True,
                         text=True, timeout=NODE_TIMEOUT_S, check=True)
    return json.loads(out.stdout)


def test_rules_in_sync():
    assert RULES_JS.read_text() == rules_js(), "extension/rules.js is stale: python3 -m tests.test_extension --write"


def test_trigger_parity():
    if not shutil.which("node"):
        return print("skipped: node not installed")
    prompts = GATE + PASS
    takes = [trigger.TAKE.search(p).group(1).strip() for p in TAKES if trigger.TAKE.search(p)]
    js = _node("const i = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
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
    ledger.resolve(a, "ai")
    b = ledger.commit("t", "buy the flat because rent keeps rising", confidence=65)
    ledger.record_ai(b, "", True)
    ledger.resolve(b, "me")
    c = ledger.commit("t", "take the job because the team is strong")
    ledger.record_ai(c, "", False, judged_by="person")
    ledger.record_final(c, "partway")
    ledger.skip("browser")
    ledger.record_drill("d1", True, True, "my answer", "it ignores the base rate")
    ledger.record_drill("d2", False, False, "my answer", "")
    events = [json.loads(line) for line in store.path().read_text().splitlines()]
    js = _node("const e = JSON.parse(require('fs').readFileSync(0, 'utf8'));"
               "const s = JG.stats(e); console.log(JSON.stringify({s, level: JG.gateLevel(s)}));", events)
    assert js["s"] == ledger.stats(), (js["s"], ledger.stats())
    assert js["level"] == ledger.gate_level()


if __name__ == "__main__":
    if "--write" in sys.argv:
        RULES_JS.write_text(rules_js())
        print(f"wrote {RULES_JS}")
    test_rules_in_sync()
    test_trigger_parity()
    test_stats_parity()
    print("ok")
