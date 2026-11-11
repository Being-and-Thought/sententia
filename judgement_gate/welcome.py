"""What `judgement-gate install` prints: what was set up, and how to try it."""
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

# The report's teal and coral, lightened enough to read on dark and light terminals.
TEAL = "\033[38;2;63;163;154m"
CORAL = "\033[38;2;224;122;95m"
BOLD = "\033[1m"
DIM = "\033[2m"
RESET = "\033[0m"

HOOK_PURPOSE = {
    "UserPromptSubmit": "asks for your own view before a decision question reaches the AI",
    "SessionStart": "reminds you of decisions still waiting to learn who was right",
    "Stop": "notes whether the answer agreed with your view",
}
DRILLS = Path(__file__).resolve().parent.parent / "drills" / "statistics.json"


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


def message(path: Path, added: bool, events: tuple[str, ...], color: bool) -> str:
    """The install summary, coloured when color is True."""
    def c(code: str, text: str) -> str:
        return f"{code}{text}{RESET}" if color else text

    status = (f"{c(TEAL, '✓')} Added the Claude Code hooks to {_home(path)}" if added
              else f"{c(TEAL, '✓')} The Claude Code hooks were already in {_home(path)}, so nothing changed")
    hooks = [f"      {c(BOLD, f'{e:<18}')}{c(DIM, HOOK_PURPOSE.get(e, ''))}" for e in events]
    backup = path.with_suffix(".json.bak")
    lines = [
        "",
        f"  {c(BOLD, 'Judgement Gate')} {c(DIM, _version())}".rstrip(),
        "",
        "  Before the AI answers a decision, you write down what you think. Later you can see how",
        "  often you kept your view, how often you changed it, and which of you turned out to be right.",
        "",
        f"  {status}",
        *hooks,
    ]
    if added and backup.exists():
        lines.append(f"  {c(DIM, 'Your previous settings are kept at ' + _home(backup))}")
    lines += [
        "",
        f"  {c(CORAL, 'To try it,')} start a new Claude Code session and ask something like",
        f"  {c(DIM, '“should I take the job offer or stay where I am”.')} It will ask for your take first,",
        "  which you give on a line of its own, with how sure you are if you like:",
        f"      {c(TEAL, 'take: stay, because the startup only has six months of runway (70%)')}",
        "",
        f"  {c(CORAL, 'Other things to run')}",
    ]
    commands = [("judgement-gate stats", "your record so far"),
                ("judgement-gate report", "the same record as a page in your browser"),
                ("claude mcp add judgement-gate -- judgement-gate-mcp", "the MCP tools as well")]
    if DRILLS.exists():
        drill = (f"judgement-gate drill {_home(DRILLS)}", "five practice cases, three with a planted mistake")
        commands.insert(0, drill)
    for cmd, why in commands:
        lines += [f"      {c(TEAL, cmd)}", f"      {c(DIM, why)}", ""]
    return "\n".join(lines)
