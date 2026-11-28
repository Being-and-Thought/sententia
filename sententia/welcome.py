"""What `sen install` shows.

In a terminal it is a short guided setup: choose where the gate runs with the arrow keys, then try the gate on a
sample question. Piped, with NO_COLOR, or with --project, it sets up without asking and prints a few plain lines.
"""
import os
import shutil
import sys
import textwrap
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
# The report's hero card: cream on deep teal, with the lilac it uses for highlights.
HERO = "\033[48;2;14;59;68m\033[38;2;251;247;233m"
LILAC = "\033[38;2;214;202;255m"
CLEAR_LINE = "\r\033[2K"
HIDE_CURSOR, SHOW_CURSOR = "\033[?25l", "\033[?25h"

MIN_WIDTH, MAX_WIDTH = 40, 62
SPINNER = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
SPIN_FRAMES = 12
SPIN_S = 0.05
MAX_KEYS = 500  # keypresses read by one menu before it settles on the current choice
MAX_TRIES = 2  # attempts at an answer in the demo

TAGLINE = "Think it through yourself, then ask the AI."
INTRO = ("It is easy to let an AI do your thinking without noticing.",
         "Before Claude answers a question that needs your judgement, this asks what you think, and keeps a "
         "record of whether you or the AI turned out right.")
LINE_S = 0.05  # pause between lines, so text arrives line by line rather than as one block
WHERE = ("Every Claude Code session", "Only this folder", "Not now")
QUESTION = "Should I take the job offer, or stay where I am?"
UP, DOWN, ENTER, QUIT = "up", "down", "enter", "quit"


def installed_version() -> str:
    try:
        return version("sententia-ai")
    except PackageNotFoundError:
        return ""


def home(path: Path) -> str:
    try:
        return "~/" + str(path.relative_to(Path.home()))
    except ValueError:
        return str(path)


def width() -> int:
    return max(MIN_WIDTH, min(MAX_WIDTH, shutil.get_terminal_size().columns - 4))


def done(title: str, note: str = "", color: bool = False, mark: str = "✓") -> str:
    """A short result: a marked title and an optional note wrapped to the terminal."""
    title = title[:1].upper() + title[1:]
    tone = CORAL if mark == "✗" else TEAL
    lines = [f"  {tone}{mark}{RESET} {BOLD}{title}{RESET}" if color else f"  {mark} {title}"]
    for part in note.splitlines():
        for line in textwrap.wrap(part, width() - 4):
            lines.append(f"    {DIM}{line}{RESET}" if color else f"    {line}")
    return "\n" + "\n".join(lines)


def message(path: Path, added: bool, color: bool = False) -> str:
    """The non-interactive install result, for pipes, NO_COLOR and --project."""
    title = "Turned on" if added else "Already on"
    return done(title, f"Saved in {home(path)}. Open a new Claude Code session to start.", color)


def _say(out, text: str, style: str = "", indent: str = "  ") -> None:
    """A paragraph of plain text wrapped to the terminal, so nothing breaks mid-word."""
    for line in textwrap.wrap(text, width() - len(indent)):
        out.write(f"{indent}{style}{line}{RESET if style else ''}\n")
        out.flush()
        time.sleep(LINE_S)


def _header(out) -> None:
    """A solid block in the report's hero colours, padded to the same width as the text below it."""
    w = width()
    lines = ["", f"{BOLD}Sententia{RESET}{HERO} {LILAC}{installed_version()}", f"{HERO}{TAGLINE}", ""]
    plain = ["", f"Sententia {installed_version()}", TAGLINE, ""]
    out.write("\n")
    for styled, text in zip(lines, plain, strict=True):
        out.write(f"  {HERO}  {styled}{HERO}{' ' * max(0, w - 2 - len(text))}{RESET}\n")
    out.write("\n")


def interactive(global_path: Path, project_path: Path, install, out=sys.stdout, read_key=None, ask=input) -> None:
    """Guided setup. install(path) adds the hooks and returns whether anything changed."""
    read_key = read_key or read_key
    _header(out)
    for paragraph in INTRO:
        _say(out, paragraph)
        out.write("\n")
    choice = choose("Where should it run?", WHERE, out, read_key)
    if choice is None or choice == 2:
        out.write("\n")
        _say(out, "Nothing was changed. Run sen install whenever you're ready.", DIM)
        out.write("\n")
        return
    path = global_path if choice == 0 else project_path
    _spin("Turning it on", out)
    added = install(path)
    out.write(f"{CLEAR_LINE}  {TEAL}✓{RESET} {'Turned on' if added else 'Already on'}"
              f" {DIM}· saved in {home(path)}{RESET}\n\n")
    try_it(out, ask)
    out.write(f"  {BOLD}To start{RESET}\n\n")
    _say(out, "Open a new Claude Code session and ask it something you would normally hand straight over.")
    out.write(f"  {DIM}Pause it at any time with{RESET} {TEAL}sen off{RESET}\n\n")


def choose(question: str, options: tuple[str, ...], out, read_key) -> int | None:
    """An arrow-key menu. Returns the chosen index, or None if the person quits."""
    out.write(f"  {BOLD}{question}{RESET}\n  {DIM}↑ ↓ to move · Enter to choose · q to quit{RESET}\n")
    current = 0
    out.write(HIDE_CURSOR)
    try:
        _draw(options, current, out)
        for _ in range(MAX_KEYS):
            key = read_key()
            if key in (ENTER, QUIT):
                answer = options[current] if key == ENTER else "cancelled"
                up = len(options) + 2  # the menu, its key hint and the question
                out.write(f"\033[{up}A{CLEAR_LINE}  {BOLD}{question}{RESET} {TEAL}{answer}{RESET}\n\033[J")
                return current if key == ENTER else None
            current = (current + (key == DOWN) - (key == UP)) % len(options)
            out.write(f"\033[{len(options)}A")
            _draw(options, current, out)
        return current
    finally:
        out.write(SHOW_CURSOR)
        out.flush()


def _draw(options: tuple[str, ...], current: int, out) -> None:
    for i, option in enumerate(options):
        mark = f"{TEAL}❯ {option}{RESET}" if i == current else f"  {DIM}{option}{RESET}"
        out.write(f"{CLEAR_LINE}    {mark}\n")
    out.flush()


def _spin(label: str, out) -> None:
    for i in range(SPIN_FRAMES):
        out.write(f"{CLEAR_LINE}  {TEAL}{SPINNER[i % len(SPINNER)]}{RESET} {label}")
        out.flush()
        time.sleep(SPIN_S)


def try_it(out, ask) -> None:
    """Let the person meet the gate on a sample question, checked by the same rules the gate uses."""
    out.write(f"  {BOLD}Try it{RESET}\n  {DIM}Enter to skip · Ctrl+C to quit{RESET}\n\n")
    _say(out, "Imagine you had asked Claude:")
    out.write(f"\n    {TEAL}“{QUESTION}”{RESET}\n\n")
    _say(out, "Before Claude answers, Sententia would ask you this. What would you do, and why?")
    for _ in range(MAX_TRIES):
        answer = ask(f"\n  {TEAL}❯{RESET} ").strip()
        if not answer:
            out.write("\n")
            return
        status, _ = trigger.check(f"{QUESTION}\ntake: {answer}")
        if status == "has_take":
            out.write(f"\n  {TEAL}✓{RESET} That's your own view, written down before the AI's.\n")
            _say(out, "In Claude Code it is saved, Claude then answers, and later you can see whether it agreed "
                      "and which of you was right. There you write it on a line that starts with take:",
                 indent="    ")
            out.write("\n")
            return
        _say(out, "Pick one option and give your main reason, for example: stay, because…", CORAL)
    out.write("\n")


KEYS = {"\x1b[A": UP, "\x1b[B": DOWN, "k": UP, "j": DOWN, "\r": ENTER, "\n": ENTER, "\x03": QUIT, "q": QUIT,
        "\xe0H": UP, "\xe0P": DOWN, "\x00H": UP, "\x00P": DOWN}  # the last four are Windows arrow keys


def read_key() -> str:
    """One keypress from the terminal, as UP, DOWN, ENTER, QUIT or the character itself."""
    ch = _read_windows() if os.name == "nt" else _read_posix()
    return KEYS.get(ch, ch)


def _read_posix() -> str:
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
    return ch


def _read_windows() -> str:
    import msvcrt
    ch = msvcrt.getwch()
    if ch in ("\x00", "\xe0"):  # arrow keys arrive as a prefix and a second character
        ch += msvcrt.getwch()
    return ch


COMMANDS = (
    ("Setup", (
        ("install", "turn it on for Claude Code"),
        ("uninstall", "remove it from Claude Code"),
        ("on, off", "turn the gate on or off everywhere"),
        ("version", "which version you have"),
    )),
    ("Your record", (
        ("stats", "your record so far"),
        ("report", "the same record as a page in your browser"),
        ("list", "every decision and its id"),
        ("final <id> kept", "after the answer: kept, partway or switched"),
        ("resolve <id> me", "once you know: me, ai, both or neither"),
        ("import <file>", "add the log downloaded from the browser"),
        ("delete <id>", "remove one decision"),
        ("clear", "delete your whole record"),
    )),
    ("Practice and teams", (
        ("drill <file>", "spot planted mistakes in AI answers"),
        ("summary <file>", "your counts for a team report"),
        ("team <files>", "combine summaries from 5 or more people"),
    )),
    ("What the words mean", (
        ("take", "your own answer and why, written before the AI's"),
        ("attack", "the strongest objection a critic could raise"),
        ("(70%)", "how sure you are"),
        ("outcome", "who turned out right"),
    )),
    ("When Claude Code holds a question", (
        ("take: ...", "reply with your take, and Claude answers"),
        ("skip", "send the question without the gate"),
        ("wrong", "it isn't a judgement call, so send it"),
        ("learn", "have the AI teach you the basics first"),
        ("help", "what these words mean"),
        ("off", "turn the gate off everywhere"),
    )),
)


def commands(color: bool) -> str:
    """Every command, grouped, for sen help."""
    def c(code: str, text: str) -> str:
        return f"{code}{text}{RESET}" if color else text

    lines = ["", f"  {c(BOLD, 'Sententia')}", f"  {c(DIM, 'Usage: sen <command>')}"]
    for group, rows in COMMANDS:
        lines += ["", f"  {c(BOLD, group)}"]
        lines += [f"    {c(TEAL, f'{cmd:<18}')}{c(DIM, what)}" for cmd, what in rows]
    return "\n".join([*lines, ""])
