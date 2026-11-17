// Generated from sententia/trigger.py by: python3 -m tests.test_extension --write
export const RULES = {
  "decision_cues": {
    "source": "\\b(should|shall) (i|we)\\b|\\bwould you (recommend|advise)\\b|\\b(recommend|advise|decide|decision)\\b|\\bworth (it|buying|doing|the)\\b|\\bpros and cons\\b|\\bbetter (to|off|option)\\b|\\bchoose\\b|\\bpick between\\b|\\b(buy|sell|rent|quit|leave|hire|fire|accept|move|switch|invest|keep|stay|take)\\b[^?]*\\bor\\b|\\bor\\b[^?]*\\b(buy|sell|rent|quit|leave|hire|fire|accept|move|switch|invest|keep|stay)(ing)?\\b|\\bwhich (one|option|offer|fund|job|candidate|is better)\\b",
    "flags": "i"
  },
  "code_words": {
    "source": "`|\\b\\w+\\.(py|ts|tsx|js|json|md|sql|go|rs|zig)\\b|\\b(file|function|variable|method|class|test|tests|bug|error|typo|rename|refactor|compile|lint|regex|stack trace|commit|branch|repo|endpoint|CI|PR|dict|list|array|script|module|import|deploy|build|CSS|HTML|SQL|API)\\b",
    "flags": "i"
  },
  "deferral": {
    "source": "\\b(idk|dunno|no idea|not sure|don'?t know|up to you|you decide|whatever you)\\b",
    "flags": "i"
  },
  "min_prompt_words": 5,
  "min_take_words": 5,
  "review_cues": {
    "source": "\\b(before|about to|ready to) (i |we )?(send|publish|submit|post|share)\\b",
    "flags": "i"
  },
  "review_marker": "!review",
  "empty": {
    "title": "No views written yet",
    "note": "The gate asks for one when a question needs your judgement."
  },
  "min_band_cases": 10,
  "levels": {
    "min_finals": 5,
    "min_scored": 20,
    "firm_switch_pct": 60,
    "firm_brier": 0.25,
    "light_brier": 0.15,
    "light_gap_s": 86400
  }
};
