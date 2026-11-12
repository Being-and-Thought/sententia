"""Claude Code adapter: hooks that enforce the gate (hard enforcement).

UserPromptSubmit gates judgement calls and work about to go out, SessionStart reminds you of decisions waiting for
an outcome, and Stop sends the answer to an independent judge if one is set up (see judgement_gate/judge.py).
Limit: Claude Code shows the agent the whole prompt, so the agent still sees your take. Use the proxy to hide it.
"""
import json
import sys
import time
from pathlib import Path

from .. import judge, ledger, prompts, store, trigger

FOLLOW_UP_WINDOW_S = 30 * 60  # a gated-looking prompt this soon after a take in the same session is a follow-up
MAX_TRANSCRIPT_LINES = 400  # only the end of the transcript is read to find the last answer
HOLD_S = 30 * 60  # a blocked question is remembered this long, so a reply of just "take: ..." answers it
MAX_HELD = 20  # sessions with a held question, oldest dropped first
MAX_HELD_CHARS = 4000
REPLY_WORDS = ("skip", "learn", "help", "off")  # one-word replies to a block; "!" is left optional, since a prompt
# starting with "!" runs as a shell command in Claude Code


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
    word = prompt.strip().strip("!").lower()
    if word in REPLY_WORDS:
        held = _held(session)
        if held:
            return _reply_word(word, held, session)
    held = _held(session) if _bare_reply(prompt) else None
    full = f"{held}\n{prompt}" if held else prompt
    result = _route(full, session)
    if result and result.get("decision") == "block":
        _hold(session, held or trigger.strip_markers(prompt))
    elif held:
        _hold(session, None)
        if result:  # tell the model which question the take answers, since the user didn't retype it
            context = result["hookSpecificOutput"]["additionalContext"]
            result["hookSpecificOutput"]["additionalContext"] = prompts.held_question(held) + context
    return result


def _route(prompt: str, session: str | None) -> dict | None:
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
        return None if _steps_back(session) else _block(
            prompts.GATE_MESSAGE + prompts.WAYS_OUT + prompts.reminder(ledger.overdue()), ways_out=False)
    if status == "weak_take":
        return _block(prompts.WEAK_TAKE)
    if status == "has_take":
        return _committed(prompt, text, session)
    return None


def _reply_word(word: str, held: str, session: str | None) -> dict:
    """skip, learn, help or off, sent on their own after a block."""
    if word == "help":
        return _block(prompts.HELP, ways_out=False)
    _hold(session, None)
    if word == "skip":
        ledger.skip("claude-code")
        return _context(prompts.held_question(held) + prompts.SKIPPED)
    if word == "off":
        store.set_enabled(False)
        return _context(prompts.held_question(held) + prompts.TURNED_OFF)
    return _context(prompts.held_question(held) + prompts.LEARN_FIRST)


def _bare_reply(prompt: str) -> bool:
    """A prompt that is only a take: or attack: line, sent after a block instead of the whole question again."""
    marker = trigger.TAKE.search(prompt) or trigger.ATTACK.search(prompt)
    return bool(marker) and len(trigger.strip_markers(prompt).split()) < trigger.MIN_PROMPT_WORDS


def _held_path() -> Path:
    return store.path().with_name("held.json")


def _held_all() -> dict:
    try:
        data = json.loads(_held_path().read_text())
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _held(session: str | None) -> str | None:
    """The question last blocked in this session, if it was blocked recently."""
    entry = _held_all().get(session or "")
    if not isinstance(entry, dict) or not isinstance(entry.get("prompt"), str):
        return None
    return entry["prompt"] if time.time() - entry.get("ts", 0) < HOLD_S else None


def _hold(session: str | None, prompt: str | None) -> None:
    """Remember (or forget, with None) the question a block held back, so the user can reply with just a take."""
    held = {k: v for k, v in _held_all().items()
            if isinstance(v, dict) and time.time() - v.get("ts", 0) < HOLD_S and k != (session or "")}
    if prompt:
        held[session or ""] = {"prompt": prompt[:MAX_HELD_CHARS], "ts": time.time()}
    held = dict(list(held.items())[-MAX_HELD:])
    _held_path().parent.mkdir(parents=True, exist_ok=True)
    _held_path().write_text(json.dumps(held))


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


def _block(reason: str, ways_out: bool = True) -> dict:
    return {"decision": "block", "reason": reason + (prompts.WAYS_OUT if ways_out else "")}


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
