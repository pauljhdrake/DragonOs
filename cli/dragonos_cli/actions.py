"""Write operations shared by the CLI commands and the TUI.

Keeping these in one place means the dashboard and the `dragon` commands
create identical files (same inbox format, same daily template).
"""

from datetime import datetime
from pathlib import Path

from .config import (
    ARCHIVE_DIR,
    DAILY_DIR,
    DRAGONOS_HOME,
    INBOX_DIR,
    KNOWLEDGE_DIR,
    META_DIR,
    PROJECTS_DIR,
    ensure_structure,
)
from .tasks import Task, parse_friendly_date
from .tasksource import get_backend
from .utils import read_body, today_str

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
    """Add a task, parsing a friendly due string ('tomorrow', 'in 3 days', ...).

    Routes through the active backend -- Zoho ToDo when connected, else local.
    """
    ensure_structure(DRAGONOS_HOME)
    due = parse_friendly_date(due_input) if due_input.strip() else None
    return get_backend().add_task(title=title, due=due)


def complete_task(task_id: str) -> bool:
    """Mark a task complete by id (Zoho ToDo when connected, else local)."""
    return get_backend().complete_task(task_id)


# -- inbox triage (shared by `dragon process` and the TUI) ----------------- #

def _slug(title: str) -> str:
    s = "".join(c if c.isalnum() or c in " -_" else "" for c in title)
    return s.replace(" ", "_").lower() or "untitled"


def _unique(path: Path) -> Path:
    """A non-clashing variant of `path` (`name.md`, `name_1.md`, ...)."""
    if not path.exists():
        return path
    i = 1
    while (cand := path.with_name(f"{path.stem}_{i}{path.suffix}")).exists():
        i += 1
    return cand


def list_projects() -> list[Path]:
    """Existing project files (excludes `_`-prefixed and README)."""
    if not PROJECTS_DIR.exists():
        return []
    return sorted(
        f for f in PROJECTS_DIR.glob("*.md")
        if not f.name.startswith("_") and f.name != "README.md"
    )


def inbox_to_task(path: Path, title: str, due_input: str = "") -> Task:
    """Turn an inbox item into a task, then remove it from the inbox."""
    task = add_task(title, due_input)
    path.unlink()
    return task


def inbox_to_knowledge(path: Path, title: str) -> Path:
    """Move an inbox item's content into a knowledge note; remove from inbox."""
    ensure_structure(DRAGONOS_HOME)
    KNOWLEDGE_DIR.mkdir(parents=True, exist_ok=True)
    dest = _unique(KNOWLEDGE_DIR / f"{_slug(title)}.md")
    dest.write_text(f"# {title}\n\n{read_body(path)}")
    path.unlink()
    return dest


def inbox_to_new_project(path: Path, title: str) -> Path:
    """Create a new project from an inbox item; remove from inbox."""
    ensure_structure(DRAGONOS_HOME)
    PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
    dest = _unique(PROJECTS_DIR / f"{_slug(title)}.md")
    dest.write_text(
        f"---\nstatus: active\ncreated: {today_str()}\n---\n\n"
        f"# {title}\n\n{read_body(path)}\n\n## Tasks\n\n- [ ]\n\n## Notes\n\n"
    )
    path.unlink()
    return dest


def inbox_to_existing_project(path: Path, title: str, project_file: Path) -> None:
    """Append an inbox item under a project's Notes section; remove from inbox."""
    addition = f"\n\n### {title}\n*Added: {today_str()}*\n\n{read_body(path)}\n"
    content = project_file.read_text()
    if "## Notes" in content:
        content = content.replace("## Notes", f"## Notes{addition}", 1)
    else:
        content += addition
    project_file.write_text(content)
    path.unlink()


def inbox_archive(path: Path) -> Path:
    """Move an inbox item to the archive (non-destructive alternative to delete)."""
    ensure_structure(DRAGONOS_HOME)
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    dest = _unique(ARCHIVE_DIR / path.name)
    path.rename(dest)
    return dest


def inbox_delete(path: Path) -> None:
    """Permanently remove an inbox item."""
    path.unlink()


def edit_task(task_id: str, title: str, due_input: str = "") -> bool:
    """Update a task's title and/or due date (friendly due string parsed)."""
    due = parse_friendly_date(due_input) if due_input.strip() else None
    return get_backend().edit_task(task_id, title=title, due=due)
