"""Briefing command - the default view when running `dragon`."""

from pathlib import Path

import click

from ..config import (
    DAILY_DIR,
    DRAGONOS_HOME,
    HANDWRITTEN_DIR,
    INBOX_DIR,
    META_DIR,
    PROJECTS_DIR,
    ensure_structure,
)
from ..utils import (
    days_ago,
    friendly_age,
    get_file_mtime,
    get_title,
    is_review_due,
    read_frontmatter,
    today_str,
)


def get_inbox_count() -> int:
    """Count items in inbox (excluding README and templates)."""
    if not INBOX_DIR.exists():
        return 0
    return len(
        [
            f
            for f in INBOX_DIR.glob("*.md")
            if not f.name.startswith("_") and f.name != "README.md"
        ]
    )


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
        elif in_focus and line.strip() and not line.startswith("What matters"):
            focus_lines.append(line.strip())

    if focus_lines:
        return focus_lines[0].lstrip("- ")
    return None


def get_stale_projects(days: int = 7) -> list[tuple[Path, int]]:
    """Get projects not touched in N days."""
    if not PROJECTS_DIR.exists():
        return []

    stale = []
    for f in PROJECTS_DIR.glob("*.md"):
        if f.name.startswith("_") or f.name == "README.md":
            continue

        frontmatter = read_frontmatter(f)
        status = frontmatter.get("status", "active")

        if status not in ("active", "paused"):
            continue

        mtime = get_file_mtime(f)
        age = days_ago(mtime)

        if age >= days:
            stale.append((f, age))

    return sorted(stale, key=lambda x: -x[1])


def get_unprocessed_handwritten() -> int:
    """Count unprocessed handwritten notes."""
    if not HANDWRITTEN_DIR.exists():
        return 0

    count = 0
    for f in HANDWRITTEN_DIR.glob("*.md"):
        if f.name.startswith("_") or f.name == "README.md":
            continue
        frontmatter = read_frontmatter(f)
        if not frontmatter.get("processed", False):
            count += 1

    return count


def get_due_soon(days: int = 3) -> list[tuple[Path, str]]:
    """Get projects with due dates in the next N days."""
    if not PROJECTS_DIR.exists():
        return []

    from datetime import date, timedelta

    from ..utils import parse_date

    upcoming = []
    today = date.today()
    threshold = today + timedelta(days=days)

    for f in PROJECTS_DIR.glob("*.md"):
        if f.name.startswith("_") or f.name == "README.md":
            continue

        frontmatter = read_frontmatter(f)
        due = frontmatter.get("due")
        status = frontmatter.get("status", "active")

        if status != "active" or not due:
            continue

        due_date = parse_date(str(due))
        if due_date and due_date <= threshold:
            upcoming.append((f, str(due)))

    return sorted(upcoming, key=lambda x: x[1])


@click.command("briefing")
def briefing():
    """Show the daily briefing."""
    ensure_structure(DRAGONOS_HOME)

    # Check for overdue reviews first
    weekly_due, weekly_overdue = is_review_due(META_DIR, "weekly")
    monthly_due, monthly_overdue = is_review_due(META_DIR, "monthly")

    if weekly_due or monthly_due:
        click.echo()
        if weekly_due:
            if weekly_overdue:
                click.secho(
                    f"Weekly review overdue ({weekly_overdue} days)", fg="yellow"
                )
            else:
                click.secho("Weekly review due (never done)", fg="yellow")
            click.echo("  Run: dragon review weekly")
        if monthly_due:
            if monthly_overdue:
                click.secho(
                    f"Monthly review overdue ({monthly_overdue} days)", fg="yellow"
                )
            else:
                click.secho("Monthly review due (never done)", fg="yellow")
            click.echo("  Run: dragon review monthly")
        click.echo()
        click.echo("─" * 40)

    click.echo()

    # Today's focus
    focus = get_today_focus()
    if focus:
        click.echo(f"Focus: {focus}")
    else:
        today_file = DAILY_DIR / f"{today_str()}.md"
        if today_file.exists():
            click.secho("Focus: [not set]", dim=True)
        else:
            click.secho("No daily log yet. Run: dragon new", dim=True)

    click.echo()

    # Counts
    inbox_count = get_inbox_count()
    if inbox_count > 0:
        click.echo(f"Inbox: {inbox_count} item{'s' if inbox_count != 1 else ''}")

    unprocessed = get_unprocessed_handwritten()
    if unprocessed > 0:
        click.echo(f"Handwritten: {unprocessed} unprocessed")

    # Due soon
    due_soon = get_due_soon()
    if due_soon:
        click.echo()
        click.secho("Due soon:", bold=True)
        for f, due in due_soon[:5]:
            click.echo(f"  {due}: {get_title(f)}")

    # Stale projects
    stale = get_stale_projects()
    if stale:
        click.echo()
        click.secho("Stale projects:", bold=True)
        for f, age in stale[:5]:
            click.echo(f"  {get_title(f)} ({friendly_age(get_file_mtime(f))})")

    click.echo()
