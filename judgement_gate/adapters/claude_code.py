"""Claude Code adapter: a UserPromptSubmit hook that enforces the gate (hard enforcement)."""
import json
import sys

from .. import ledger, prompts, trigger


def main() -> None:
    prompt = json.load(sys.stdin).get("prompt", "")
    status, take = trigger.check(prompt)
    if status == "needs_take":
        print(json.dumps({"decision": "block", "reason": prompts.GATE_MESSAGE}))
    elif status == "has_take":
        did = ledger.commit(prompt, take, source="claude-code")
        # ponytail: the agent still sees the take in the prompt, so sycophancy risk remains.
        # A proxy adapter can strip it with trigger.strip_take before forwarding.
        print(json.dumps({
            "hookSpecificOutput": {
                "hookEventName": "UserPromptSubmit",
                "additionalContext": prompts.committed(take, did),
            }
        }))


if __name__ == "__main__":
    main()
