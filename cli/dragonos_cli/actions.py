"""Write operations shared by the CLI commands and the TUI.

Keeping these in one place means the dashboard and the `dragon` commands
create identical files (same inbox format, same daily template).
"""

from datetime import datetime
from pathlib import Path

from .config import (
    DAILY_DIR,
    DRAGONOS_HOME,
    INBOX_DIR,
    META_DIR,
    ensure_structure,
)
from .tasks import Task, TaskManager, parse_friendly_date
from .utils import today_str

DAILY_TEMPLATE = """---
date: {date}
energy:
---

# {date}

## Focus

What matters most today?

-

## Tasks

- [ ]

## Notes

## End of Day

*What worked? What didn't? What carries forward?*

"""


def capture_to_inbox(text: str) -> Path:
    """Write a quick capture to the inbox and return its path."""
    ensure_structure(DRAGONOS_HOME)
    now = datetime.now()
    inbox_file = INBOX_DIR / f"{now.strftime('%Y%m%d_%H%M%S')}.md"
    inbox_file.write_text(
        f"# {text}\n\n---\n*Captured: {now.strftime('%Y-%m-%d %H:%M')}*\n"
    )
    return inbox_file


def ensure_today_log() -> Path:
    """Return today's daily-log path, creating it from the template if missing."""
    ensure_structure(DRAGONOS_HOME)
    path = DAILY_DIR / f"{today_str()}.md"
    if not path.exists():
        path.write_text(DAILY_TEMPLATE.format(date=today_str()))
    return path


def add_task(title: str, due_input: str = "") -> Task:
    """Add a task, parsing a friendly due string ('tomorrow', 'in 3 days', ...)."""
    ensure_structure(DRAGONOS_HOME)
    due = parse_friendly_date(due_input) if due_input.strip() else None
    return TaskManager(META_DIR).add_task(title=title, due=due)


def complete_task(task_id: str) -> bool:
    """Mark a task complete by id."""
    return TaskManager(META_DIR).complete_task(task_id)
