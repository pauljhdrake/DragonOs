"""Write operations shared by the CLI commands and the TUI.

Keeping these in one place means the dashboard and the `dragon` commands
create identical files (same inbox format, same daily template).
"""

from datetime import date, datetime, timedelta
from pathlib import Path

from .config import (
    ARCHIVE_DIR,
    DAILY_DIR,
    DRAGONOS_HOME,
    INBOX_DIR,
    KNOWLEDGE_DIR,
    META_DIR,
    MONTHLY_DIR,
    PROJECTS_DIR,
    WEEKLY_DIR,
    ensure_structure,
)
from .tasks import Task, parse_friendly_date
from .tasksource import get_backend
from .utils import (
    iso_week_str,
    month_str,
    parse_date,
    read_body,
    read_frontmatter,
    today_str,
)

DAILY_TEMPLATE = """---
date: {date}
energy:
---

# {date}

## Focus

_The one thing that makes today a win:_

-

## Log

_Timestamped scratch -- decisions, blockers, what happened. Capture, don't compose._

-

## Tasks

- [ ]

## Shutdown

- **Win:**
- **Friction:**
- **Carry:**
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


def append_to_log(text: str, when: datetime | None = None) -> Path:
    """Append a timestamped bullet under today's ``## Log`` section.

    Creates today's log from the template first if it doesn't exist. The
    timestamp is generated here, so callers only supply the text.
    """
    path = ensure_today_log()
    when = when or datetime.now()
    entry = f"- {when.strftime('%H:%M')} {text.strip()}"

    lines = path.read_text().splitlines()

    # Locate the ## Log heading. Older logs may not have one -- append a
    # section rather than losing the entry.
    start = next((i for i, ln in enumerate(lines) if ln.strip() == "## Log"), None)
    if start is None:
        block = [""] if lines and lines[-1].strip() else []
        lines += block + ["## Log", "", entry, ""]
        path.write_text("\n".join(lines).rstrip() + "\n")
        return path

    # The section runs until the next ## heading (or end of file).
    end = next(
        (i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")),
        len(lines),
    )

    section = lines[start + 1 : end]
    section = [ln for ln in section if ln.strip() != "-"]  # drop template placeholder
    while section and not section[-1].strip():  # trim trailing blanks
        section.pop()
    if section and section[-1].lstrip().startswith("_"):  # keep prompt readable
        section.append("")
    section += [entry, ""]

    path.write_text("\n".join(lines[: start + 1] + section + lines[end:]).rstrip() + "\n")
    return path


# -- weekly / monthly review notes ----------------------------------------- #

WEEKLY_TEMPLATE = """---
type: weekly-review
week: {week}
created: {date}
---

# Week of {date} ({week})

## Story of the week

_2-3 sentences. What actually happened?_


## Signal

_Harvested from this week's daily logs._

{signal}

## Projects

_Status changes, what stalled, blocked vs. just forgotten._


## Next week

- Focus:
- Carry-overs:
"""

MONTHLY_TEMPLATE = """---
type: monthly-review
month: {month}
created: {date}
---

# {month} review

## Themes

_What did the weeklies keep circling? Name 2-4 threads._


## This month's weekly reviews

{weeklies}

## Energy & capacity

_The monthly arc. Which stretches were good, and why?_

{energy}

## Projects: the honest cut

_Progressed / archive / kill. Killing counts._


## Governance

_Decisions made, risks accepted, lessons -- from 40_governance/._


## System adjustment

_Where did DragonOS itself create friction? One change for next month._
"""


def _daily_logs_since(days: int) -> list[Path]:
    """Daily-log files (YYYY-MM-DD.md) from the last `days` days, oldest first."""
    if not DAILY_DIR.exists():
        return []
    cutoff = date.today() - timedelta(days=days)
    found = []
    for f in DAILY_DIR.glob("*.md"):
        if f.name.startswith("_"):
            continue
        d = parse_date(f.stem)
        if d is not None and d >= cutoff:
            found.append((d, f))
    return [f for _, f in sorted(found)]


def harvest_dailies(days: int) -> dict:
    """Pull energy numbers and Win/Friction/Carry lines from recent daily logs."""
    energies: list[tuple[str, object]] = []
    buckets: dict[str, list[tuple[str, str]]] = {"Win": [], "Friction": [], "Carry": []}

    for f in _daily_logs_since(days):
        stamp = f.stem
        energy = read_frontmatter(f).get("energy")
        if energy not in (None, ""):
            energies.append((stamp, energy))
        for line in f.read_text().splitlines():
            s = line.strip()
            for label in buckets:
                marker = f"**{label}:**"
                if marker in s:
                    text = s.split(marker, 1)[1].strip()
                    if text:
                        buckets[label].append((stamp, text))

    return {"energies": energies, **buckets}


def _energy_summary(energies: list[tuple[str, object]]) -> str:
    """A one-line energy readout, with an average over the numeric values."""
    if not energies:
        return "_(none logged)_"
    values = ", ".join(f"{v}" for _, v in energies)
    nums = [v for _, v in energies if isinstance(v, (int, float))]
    avg = f" (avg {sum(nums) / len(nums):.1f})" if nums else ""
    return f"{values}{avg}"


def _format_signal(harvest: dict) -> str:
    """Render harvested daily signal as a pre-filled Markdown block."""
    lines = [f"**Energy:** {_energy_summary(harvest['energies'])}", ""]
    for label, heading in (("Win", "Wins"), ("Friction", "Recurring friction")):
        lines.append(f"**{heading}:**")
        items = harvest[label]
        if items:
            lines += [f"- {text} _({stamp})_" for stamp, text in items]
        else:
            lines.append("- _(none logged)_")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def create_weekly_note() -> Path:
    """Create this week's review note, pre-filled with the week's daily signal."""
    ensure_structure(DRAGONOS_HOME)
    WEEKLY_DIR.mkdir(parents=True, exist_ok=True)
    dest = WEEKLY_DIR / f"{iso_week_str()}.md"
    if not dest.exists():
        dest.write_text(
            WEEKLY_TEMPLATE.format(
                week=iso_week_str(),
                date=today_str(),
                signal=_format_signal(harvest_dailies(7)),
            )
        )
    return dest


def _weekly_note_links(days: int) -> str:
    """Bullet list of recent weekly-review notes, or a placeholder if none."""
    if not WEEKLY_DIR.exists():
        return "- _(no weekly reviews yet)_"
    cutoff = date.today() - timedelta(days=days)
    notes = [
        f
        for f in sorted(WEEKLY_DIR.glob("*.md"))
        if not f.name.startswith("_")
        and date.fromtimestamp(f.stat().st_mtime) >= cutoff
    ]
    if not notes:
        return "- _(no weekly reviews this month)_"
    return "\n".join(f"- [[{f.stem}]]" for f in notes)


def create_monthly_note() -> Path:
    """Create this month's review note, pointing at the month's weekly reviews."""
    ensure_structure(DRAGONOS_HOME)
    MONTHLY_DIR.mkdir(parents=True, exist_ok=True)
    dest = MONTHLY_DIR / f"{month_str()}.md"
    if not dest.exists():
        dest.write_text(
            MONTHLY_TEMPLATE.format(
                month=month_str(),
                date=today_str(),
                weeklies=_weekly_note_links(30),
                energy=f"**Energy:** {_energy_summary(harvest_dailies(30)['energies'])}",
            )
        )
    return dest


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
