"""Claude Code adapter: hooks that enforce the gate (hard enforcement).

UserPromptSubmit gates judgement calls and work about to go out, SessionStart reminds you of decisions waiting for
an outcome, and Stop sends the answer to an independent judge if one is set up (see judgement_gate/judge.py).
Limit: Claude Code shows the agent the whole prompt, so the agent still sees your take. Use the proxy to hide it.
"""
import json
import sys
from pathlib import Path

from .. import judge, ledger, prompts, store, trigger

FOLLOW_UP_WINDOW_S = 30 * 60  # a gated-looking prompt this soon after a take in the same session is a follow-up
MAX_TRANSCRIPT_LINES = 400  # only the end of the transcript is read to find the last answer


def decide(event: dict) -> dict | None:
    """Hook output for one hook event, or None to let it through untouched."""
    name = event.get("hook_event_name")
    if name == "SessionStart":
        return session_start()
    if name == "Stop":
        return judge_answer(event)
    prompt, session = event.get("prompt"), event.get("session_id")
    if not isinstance(prompt, str) or not store.enabled():
        return None
    session = session if isinstance(session, str) else None
    status, text = trigger.check(prompt)
    if status == "skip" and trigger.SKIP in prompt:
        ledger.skip("claude-code")
    if status == "learn":
        return _context(prompts.LEARN_FIRST)
    if status == "needs_attack":
        return _block(prompts.REVIEW_GATE)
    if status == "weak_attack":
        return _block(prompts.WEAK_ATTACK)
    if status == "has_attack":
        return _context(prompts.review(text))
    if status == "needs_take":
        return None if _steps_back(session) else _block(prompts.GATE_MESSAGE + prompts.reminder(ledger.overdue()))
    if status == "weak_take":
        return _block(prompts.WEAK_TAKE)
    if status == "has_take":
        return _committed(prompt, text, session)
    return None


def _steps_back(session: str | None) -> bool:
    """A follow-up in the same session, or a user with a long, well-calibrated record who gave a view today."""
    if session and ledger.recent(FOLLOW_UP_WINDOW_S, session):
        return True
    return ledger.gate_level() == "light" and ledger.recent(ledger.LIGHT_GAP_S)


def _committed(prompt: str, take: str, session: str | None) -> dict:
    text, confidence = trigger.split_confidence(take)
    if confidence is None and ledger.gate_level() == "firm":
        return _block(prompts.FIRM_TAKE)
    did = ledger.commit(prompt, text, source="claude-code", confidence=confidence, session=session)
    context = prompts.committed(text, did)
    overdue = ledger.overdue()
    if overdue:
        context += "\nAt the end of your answer, remind the user:" + prompts.reminder(overdue)
    return _context(context)


def _block(reason: str) -> dict:
    return {"decision": "block", "reason": reason}


def _context(text: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": text}}


def session_start() -> dict | None:
    """Show the user decisions still waiting for an outcome when a Claude Code session starts."""
    overdue = ledger.overdue()
    if not overdue or not store.enabled():
        return None
    return {"systemMessage": "Judgement Gate: " + prompts.reminder(overdue).strip()}


def judge_answer(event: dict) -> None:
    """After Claude answers, have the independent judge decide whether it agreed with this session's latest take.
    Never blocks, and does nothing unless a judge is set up."""
    session = event.get("session_id")
    if not isinstance(session, str) or not store.enabled() or judge.config() is None:
        return None
    record = ledger.awaiting_judge(session, FOLLOW_UP_WINDOW_S)
    if record is None:
        return None
    answer = event.get("last_assistant_message")
    if not isinstance(answer, str) or not answer.strip():
        answer = last_answer(event.get("transcript_path"))
    agrees = judge.agrees(record["take"], answer) if answer else None
    if agrees is not None:
        ledger.record_ai(record["id"], answer, agrees, judged_by="judge")
    return None


def last_answer(transcript_path) -> str:
    """The text of Claude's last reply, read from the end of the session transcript. '' if it can't be found."""
    if not isinstance(transcript_path, str) or not Path(transcript_path).is_file():
        return ""
    parts: list[str] = []
    for line in reversed(Path(transcript_path).read_text().splitlines()[-MAX_TRANSCRIPT_LINES:]):
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        message = entry.get("message") if isinstance(entry, dict) else None
        if not isinstance(message, dict):
            continue
        content = message.get("content")
        if entry.get("type") == "user" and isinstance(content, str):
            break  # the prompt this reply answered
        if entry.get("type") == "assistant" and isinstance(content, list):
            parts.extend(b["text"] for b in reversed(content)
                         if isinstance(b, dict) and b.get("type") == "text" and isinstance(b.get("text"), str))
    return "\n".join(reversed(parts)).strip()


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
