"""Shared data-gathering layer for DragonOS.

Pure functions that read the DragonOS filesystem and return plain data.
No rendering here -- both the CLI (briefing) and the TUI import from this
module so the two interfaces stay in sync.
"""

from datetime import date, timedelta
from pathlib import Path

from .config import (
    DAILY_DIR,
    HANDWRITTEN_DIR,
    INBOX_DIR,
    PROJECTS_DIR,
)
from .utils import (
    days_ago,
    get_file_mtime,
    get_title,
    parse_date,
    read_frontmatter,
    today_str,
)


def _real_notes(directory: Path):
    """Yield note files in a directory, skipping templates and READMEs."""
    if not directory.exists():
        return
    for f in directory.glob("*.md"):
        if f.name.startswith("_") or f.name == "README.md":
            continue
        yield f


def get_inbox_count() -> int:
    """Count items in inbox (excluding README and templates)."""
    return sum(1 for _ in _real_notes(INBOX_DIR))


def get_inbox_paths(limit: int | None = None) -> list[Path]:
    """Return inbox note paths, most recently modified first."""
    paths = sorted(_real_notes(INBOX_DIR), key=get_file_mtime, reverse=True)
    return paths[:limit] if limit is not None else paths


def get_inbox_items(limit: int = 5) -> list[tuple[str, date]]:
    """Return (title, mtime) for the most recently modified inbox items."""
    return [(get_title(f), get_file_mtime(f)) for f in get_inbox_paths(limit)]


def get_today_focus() -> str | None:
    """Get today's focus from the daily log if it exists."""
    today_file = DAILY_DIR / f"{today_str()}.md"
    if not today_file.exists():
        return None

    content = today_file.read_text()

    # Look for content under ## Focus heading
    lines = content.split("\n")
    in_focus = False
    focus_lines = []

    for line in lines:
        if line.startswith("## Focus"):
            in_focus = True
            continue
        elif line.startswith("## ") and in_focus:
            break
        elif in_focus and line.strip():
            stripped = line.strip()
            # Skip the italic placeholder prompt and empty bullets.
            if stripped.startswith(("_", "*", "What matters")):
                continue
            if stripped.lstrip("- ").strip():
                focus_lines.append(stripped)

    if focus_lines:
        return focus_lines[0].lstrip("- ")
    return None


def today_log_exists() -> bool:
    """Return True if today's daily log has been created."""
    return (DAILY_DIR / f"{today_str()}.md").exists()


def get_yesterday_wins() -> list[str]:
    """Get completed tasks from yesterday's daily log."""
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    yesterday_file = DAILY_DIR / f"{yesterday}.md"

    if not yesterday_file.exists():
        return []

    content = yesterday_file.read_text()
    wins = []

    # Look for checked tasks
    for line in content.split("\n"):
        stripped = line.strip()
        if stripped.startswith("- [x]") or stripped.startswith("- [X]"):
            task = stripped[5:].strip()
            if task:
                wins.append(task)

    return wins[:5]  # Max 5 wins


def get_stale_projects(days: int = 7) -> list[tuple[Path, int]]:
    """Get projects not touched in N days."""
    stale = []
    for f in _real_notes(PROJECTS_DIR):
        frontmatter = read_frontmatter(f)
        status = frontmatter.get("status", "active")

        if status not in ("active", "paused"):
            continue

        age = days_ago(get_file_mtime(f))
        if age >= days:
            stale.append((f, age))

    return sorted(stale, key=lambda x: -x[1])


def get_unprocessed_handwritten() -> int:
    """Count unprocessed handwritten notes."""
    count = 0
    for f in _real_notes(HANDWRITTEN_DIR):
        frontmatter = read_frontmatter(f)
        if not frontmatter.get("processed", False):
            count += 1
    return count


def get_due_soon(days: int = 3) -> list[tuple[Path, str]]:
    """Get projects with due dates in the next N days."""
    upcoming = []
    threshold = date.today() + timedelta(days=days)

    for f in _real_notes(PROJECTS_DIR):
        frontmatter = read_frontmatter(f)
        due = frontmatter.get("due")
        status = frontmatter.get("status", "active")

        if status != "active" or not due:
            continue

        due_date = parse_date(str(due))
        if due_date and due_date <= threshold:
            upcoming.append((f, str(due)))

    return sorted(upcoming, key=lambda x: x[1])
