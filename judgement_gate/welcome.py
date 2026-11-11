"""What `judgement-gate install` shows.

In a terminal it is a short guided setup: choose where the gate runs with the arrow keys, then try the gate on a
sample question. Piped, with NO_COLOR, or with --project, it sets up without asking and prints a few plain lines.
"""
import sys
import time
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from . import trigger

# The report's teal and coral, lightened enough to read on dark and light terminals.
TEAL = "\033[38;2;63;163;154m"
CORAL = "\033[38;2;224;122;95m"
BOLD = "\033[1m"
DIM = "\033[2m"
RESET = "\033[0m"
CLEAR_LINE = "\r\033[2K"
HIDE_CURSOR, SHOW_CURSOR = "\033[?25l", "\033[?25h"

SPINNER = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
SPIN_FRAMES = 12
SPIN_S = 0.05
MAX_KEYS = 500  # keypresses read by one menu before it settles on the current choice
MAX_TRIES = 2  # attempts at a take in the demo

WHERE = ("in every Claude Code session", "only in this folder", "not now")
QUESTION = "should I take the job offer or stay where I am?"
UP, DOWN, ENTER, QUIT = "up", "down", "enter", "quit"


def _version() -> str:
    try:
        return version("judgement-gate")
    except PackageNotFoundError:
        return ""


def _home(path: Path) -> str:
    try:
        return "~/" + str(path.relative_to(Path.home()))
    except ValueError:
        return str(path)


def message(path: Path, added: bool) -> str:
    """The plain result, for pipes, NO_COLOR and --project."""
    done = f"Added the hooks to {_home(path)}" if added else f"The hooks were already in {_home(path)}"
    return f"Judgement Gate: {done}.\nOpen a new Claude Code session to start. judgement-gate off pauses it."


def interactive(global_path: Path, project_path: Path, install, out=sys.stdout, read_key=None, ask=input) -> None:
    """Guided setup. install(path) adds the hooks and returns whether anything changed."""
    read_key = read_key or _read_key
    out.write(f"\n  {BOLD}Judgement Gate{RESET} {DIM}{_version()}{RESET}\n\n")
    out.write("  When you ask Claude Code to make a judgement call,\n")
    out.write("  this asks for your own answer before Claude replies.\n\n")
    choice = choose("Turn it on", WHERE, out, read_key)
    if choice is None or choice == 2:
        out.write(f"\n  {DIM}Nothing changed. Run judgement-gate install when you're ready.{RESET}\n\n")
        return
    path = global_path if choice == 0 else project_path
    _spin("Turning it on", out)
    added = install(path)
    out.write(f"{CLEAR_LINE}  {TEAL}✓{RESET} {'On' if added else 'Already on'}. "
              f"{DIM}Saved in {_home(path)}{RESET}\n\n")
    try_it(out, ask)
    out.write(f"  Open a new Claude Code session to start.\n  {DIM}To pause it anywhere: judgement-gate off{RESET}\n\n")


def choose(question: str, options: tuple[str, ...], out, read_key) -> int | None:
    """An arrow-key menu. Returns the chosen index, or None if the person quits."""
    out.write(f"  {question}\n")
    current = 0
    out.write(HIDE_CURSOR)
    try:
        _draw(options, current, out)
        for _ in range(MAX_KEYS):
            key = read_key()
            if key == ENTER:
                out.write(f"\033[{len(options) + 1}A{CLEAR_LINE}  {question} {TEAL}{options[current]}{RESET}\n\033[J")
                return current
            if key == QUIT:
                return None
            current = (current + (key == DOWN) - (key == UP)) % len(options)
            out.write(f"\033[{len(options)}A")
            _draw(options, current, out)
        return current
    finally:
        out.write(SHOW_CURSOR)
        out.flush()


def _draw(options: tuple[str, ...], current: int, out) -> None:
    for i, option in enumerate(options):
        mark = f"{TEAL}›{RESET} {option}" if i == current else f"  {DIM}{option}{RESET}"
        out.write(f"{CLEAR_LINE}  {mark}\n")
    out.flush()


def _spin(label: str, out) -> None:
    for i in range(SPIN_FRAMES):
        out.write(f"{CLEAR_LINE}  {TEAL}{SPINNER[i % len(SPINNER)]}{RESET} {label}")
        out.flush()
        time.sleep(SPIN_S)


def try_it(out, ask) -> None:
    """Let the person meet the gate on a sample question, checked by the same rules the gate uses."""
    out.write("  Here's how it works. Say you asked Claude:\n")
    out.write(f"  {TEAL}{QUESTION}{RESET}\n\n")
    out.write("  Before Claude answers, you'd be asked what you\n")
    out.write("  would do and why. Try it, or press Enter to skip.\n")
    for _ in range(MAX_TRIES):
        take = ask("  › ").strip()
        if not take:
            out.write("\n")
            return
        status, _ = trigger.check(f"{QUESTION}\ntake: {take}")
        if status == "has_take":
            out.write(f"\n  {TEAL}✓{RESET} Good. In Claude Code your answer is saved before\n")
            out.write("    Claude replies, so later you can see whether it\n    agreed and which of you was right.\n")
            out.write(f"  {DIM}There you add it on a line starting take:{RESET}\n\n")
            return
        out.write(f"  {CORAL}Pick one and give a reason, e.g. stay, because...{RESET}\n")
    out.write("\n")


def _read_key() -> str:
    """One keypress from the terminal, as UP, DOWN, ENTER, QUIT or the character itself."""
    import termios
    import tty
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        ch = sys.stdin.read(1)
        if ch == "\x1b":
            ch += sys.stdin.read(2)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
    keys = {"\x1b[A": UP, "\x1b[B": DOWN, "k": UP, "j": DOWN, "\r": ENTER, "\n": ENTER, "\x03": QUIT, "q": QUIT}
    return keys.get(ch, ch)
