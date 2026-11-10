"""Claude Code adapter: a UserPromptSubmit hook that enforces the gate (hard enforcement).

Limit: Claude Code shows the agent the whole prompt, so the agent still sees your take. Use the proxy to hide it.
"""
import json
import sys

from .. import ledger, prompts, store, trigger

FOLLOW_UP_WINDOW_S = 30 * 60  # a gated-looking prompt this soon after a take in the same session is a follow-up


def decide(event: dict) -> dict | None:
    """Hook output for one hook event, or None to let it through untouched."""
    if event.get("hook_event_name") == "SessionStart":
        return session_start()
    prompt, session = event.get("prompt"), event.get("session_id")
    if not isinstance(prompt, str) or not store.enabled():
        return None
    status, take = trigger.check(prompt)
    if status == "learn":
        return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": prompts.LEARN_FIRST}}
    if status == "needs_take" and isinstance(session, str) and ledger.recent_in_session(session, FOLLOW_UP_WINDOW_S):
        return None
    if status == "needs_take":
        return {"decision": "block", "reason": prompts.GATE_MESSAGE + prompts.reminder(ledger.overdue())}
    if status == "weak_take":
        return {"decision": "block", "reason": prompts.WEAK_TAKE}
    if status != "has_take":
        return None
    text, confidence = trigger.split_confidence(take)
    did = ledger.commit(prompt, text, source="claude-code", confidence=confidence,
                        session=session if isinstance(session, str) else None)
    context = prompts.committed(text, did)
    overdue = ledger.overdue()
    if overdue:
        context += "\nAt the end of your answer, remind the user:" + prompts.reminder(overdue)
    return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": context}}


def session_start() -> dict | None:
    """Show the user decisions still waiting for an outcome when a Claude Code session starts."""
    overdue = ledger.overdue()
    if not overdue or not store.enabled():
        return None
    return {"systemMessage": "Judgement Gate:" + prompts.reminder(overdue)}


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError as e:
        # A non-zero exit other than 2 is a non-blocking error: Claude Code shows it and the prompt proceeds.
        sys.exit(f"judgement-gate-hook: bad hook input: {e}")
    out = decide(event) if isinstance(event, dict) else None
    if out:
        print(json.dumps(out))


if __name__ == "__main__":
    main()
