// Generated from judgement_gate/trigger.py by: python3 -m tests.test_extension --write
globalThis.JG_RULES = {
  "decision_cues": {
    "source": "\\b(should|shall) (i|we)\\b|\\bwould you (recommend|advise)\\b|\\b(recommend|advise|decide|decision)\\b|\\bworth (it|buying|doing|the)\\b|\\bpros and cons\\b|\\bbetter (to|off|option)\\b|\\bchoose\\b|\\bpick between\\b|\\b(buy|sell|rent|quit|leave|hire|fire|accept|move|switch|invest|keep|stay|take)\\b[^?]*\\bor\\b|\\bor\\b[^?]*\\b(buy|sell|rent|quit|leave|hire|fire|accept|move|switch|invest|keep|stay|take)(ing)?\\b|\\bwhich (one|option|offer|fund|job|candidate|is better)\\b",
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
  "min_take_words": 5
};
