"""Review commands - inbox, projects, stale, unprocessed, review weekly/monthly."""

from pathlib import Path

import click

from ..actions import create_monthly_note, create_weekly_note
from ..config import (
    DRAGONOS_HOME,
    HANDWRITTEN_DIR,
    INBOX_DIR,
    META_DIR,
    PROJECTS_DIR,
    ensure_structure,
    get_editor,
)
from ..utils import (
    days_ago,
    friendly_age,
    get_file_mtime,
    get_title,
    load_reviews_meta,
    open_in_editor,
    read_frontmatter,
    save_reviews_meta,
    today_str,
)


@click.command("inbox")
@click.option("--open", "open_file", is_flag=True, help="Open inbox directory")
def inbox(open_file: bool):
    """List items in the inbox."""
    ensure_structure(DRAGONOS_HOME)

    if not INBOX_DIR.exists():
        click.echo("Inbox is empty.")
        return

    items = []
    for f in INBOX_DIR.glob("*.md"):
        if not f.name.startswith("_") and f.name != "README.md":
            items.append(f)

    if not items:
        click.echo("Inbox is empty.")
        return

    items.sort(key=lambda f: f.stat().st_mtime, reverse=True)

    click.echo(f"Inbox: {len(items)} item{'s' if len(items) != 1 else ''}\n")

    for f in items:
        title = get_title(f)
        age = friendly_age(get_file_mtime(f))
        click.echo(f"  {title[:60]}")
        click.secho(f"    {f.name} ({age})", dim=True)

    if open_file:
        editor = get_editor()
        open_in_editor(INBOX_DIR, editor)


@click.command("projects")
@click.option(
    "--all", "show_all", is_flag=True, help="Show all projects including paused"
)
def projects(show_all: bool):
    """List active projects."""
    ensure_structure(DRAGONOS_HOME)

    if not PROJECTS_DIR.exists():
        click.echo("No projects yet.")
        return

    items = []
    for f in PROJECTS_DIR.glob("*.md"):
        if not f.name.startswith("_") and f.name != "README.md":
            items.append(f)

    if not items:
        click.echo("No projects yet.")
        return

    active = []
    paused = []

    for f in items:
        frontmatter = read_frontmatter(f)
        status = frontmatter.get("status", "active")
        mtime = get_file_mtime(f)

        if status == "active":
            active.append((f, mtime, frontmatter))
        elif status == "paused" and show_all:
            paused.append((f, mtime, frontmatter))

    active.sort(key=lambda x: x[1], reverse=True)
    paused.sort(key=lambda x: x[1], reverse=True)

    if active:
        click.secho("Active projects:", bold=True)
        for f, mtime, fm in active:
            title = get_title(f)
            age = friendly_age(mtime)
            due = fm.get("due", "")
            due_str = f" (due: {due})" if due else ""
            click.echo(f"  {title}{due_str}")
            click.secho(f"    Last touched: {age}", dim=True)
        click.echo()

    if paused:
        click.secho("Paused projects:", bold=True)
        for f, mtime, fm in paused:
            title = get_title(f)
            age = friendly_age(mtime)
            click.echo(f"  {title}")
            click.secho(f"    Last touched: {age}", dim=True)
        click.echo()

    if not active and not paused:
        click.echo("No active projects.")


@click.command("stale")
@click.option("--days", default=7, help="Days threshold for staleness")
def stale(days: int):
    """List stale items not touched in N days."""
    ensure_structure(DRAGONOS_HOME)

    stale_items = []

    if PROJECTS_DIR.exists():
        for f in PROJECTS_DIR.glob("*.md"):
            if f.name.startswith("_") or f.name == "README.md":
                continue
            frontmatter = read_frontmatter(f)
            status = frontmatter.get("status", "active")
            if status != "active":
                continue
            mtime = get_file_mtime(f)
            age = days_ago(mtime)
            if age >= days:
                stale_items.append(("project", f, age))

    if INBOX_DIR.exists():
        for f in INBOX_DIR.glob("*.md"):
            if f.name.startswith("_") or f.name == "README.md":
                continue
            mtime = get_file_mtime(f)
            age = days_ago(mtime)
            if age >= days:
                stale_items.append(("inbox", f, age))

    if not stale_items:
        click.echo(f"Nothing stale (threshold: {days} days)")
        return

    stale_items.sort(key=lambda x: -x[2])

    click.echo(f"Stale items (>{days} days):\n")

    for item_type, f, age in stale_items:
        title = get_title(f)
        click.echo(f"  [{item_type}] {title}")
        click.secho(f"    {friendly_age(get_file_mtime(f))}", dim=True)


@click.command("unprocessed")
def unprocessed():
    """List unprocessed handwritten notes."""
    ensure_structure(DRAGONOS_HOME)

    if not HANDWRITTEN_DIR.exists():
        click.echo("No handwritten notes.")
        return

    items = []
    for f in HANDWRITTEN_DIR.glob("*.md"):
        if f.name.startswith("_") or f.name == "README.md":
            continue
        frontmatter = read_frontmatter(f)
        if not frontmatter.get("processed", False):
            items.append((f, get_file_mtime(f)))

    if not items:
        click.echo("All handwritten notes are processed.")
        return

    items.sort(key=lambda x: x[1])

    click.echo(f"Unprocessed handwritten notes: {len(items)}\n")

    for f, mtime in items:
        title = get_title(f)
        age = friendly_age(mtime)
        click.echo(f"  {title}")
        click.secho(f"    {f.name} ({age})", dim=True)


@click.command("review")
@click.argument("review_type", type=click.Choice(["weekly", "monthly"]))
@click.option(
    "--no-edit", is_flag=True, help="Write the review note without opening the editor"
)
def review(review_type: str, no_edit: bool):
    """Start a weekly or monthly review."""
    ensure_structure(DRAGONOS_HOME)

    click.echo()
    click.secho(f"Starting {review_type} review...", bold=True)
    click.echo()

    if review_type == "weekly":
        _weekly_review()
        note = create_weekly_note()
    else:
        _monthly_review()
        note = create_monthly_note()

    reviews = load_reviews_meta(META_DIR)
    reviews[review_type]["last"] = today_str()
    save_reviews_meta(META_DIR, reviews)

    interval = reviews[review_type].get(
        "interval_days", 7 if review_type == "weekly" else 30
    )
    from datetime import date, timedelta

    next_due = date.today() + timedelta(days=interval)

    click.echo()
    click.secho(f"{review_type.capitalize()} review complete!", fg="green", bold=True)
    click.echo(f"Review note: {note}")
    click.echo(f"Next due: {next_due.isoformat()}")

    if not no_edit:
        open_in_editor(note, get_editor())


def _weekly_review():
    """Run the weekly review process."""
    inbox_items = []
    if INBOX_DIR.exists():
        for f in INBOX_DIR.glob("*.md"):
            if not f.name.startswith("_") and f.name != "README.md":
                inbox_items.append(f)

    if inbox_items:
        click.secho(f"1. Process inbox ({len(inbox_items)} items)", bold=True)
        click.echo(
            "   Each item becomes: a project task, knowledge note, decision, or deleted"
        )
        click.echo("   Open inbox: dragon inbox --open")
        click.echo()
        click.pause("   Press any key when inbox is processed...")
        click.echo()
    else:
        click.secho("1. Inbox is empty", bold=True, fg="green")
        click.echo()

    click.secho("2. Review active projects", bold=True)

    if PROJECTS_DIR.exists():
        active = []
        for f in PROJECTS_DIR.glob("*.md"):
            if f.name.startswith("_") or f.name == "README.md":
                continue
            if read_frontmatter(f).get("status", "active") == "active":
                active.append(f)

        if active:
            click.echo(f"   {len(active)} active projects")
            click.echo("   - Update statuses")
            click.echo("   - Note what's stalled")
            click.echo("   - Identify blocked vs forgotten")
            click.echo()
            click.pause("   Press any key when projects reviewed...")
            click.echo()
        else:
            click.echo("   No active projects")
            click.echo()

    click.secho("3. Check stale items", bold=True)
    click.echo("   Run: dragon stale")
    click.echo()
    click.pause("   Press any key to continue...")
    click.echo()

    if HANDWRITTEN_DIR.exists():
        unproc = []
        for f in HANDWRITTEN_DIR.glob("*.md"):
            if f.name.startswith("_") or f.name == "README.md":
                continue
            if not read_frontmatter(f).get("processed", False):
                unproc.append(f)

        if unproc:
            click.secho(f"4. Unprocessed handwritten notes: {len(unproc)}", bold=True)
            click.echo("   Run: dragon unprocessed")
            click.echo()
            click.pause("   Press any key when done...")
            click.echo()
        else:
            click.secho("4. All handwritten notes processed", bold=True, fg="green")
            click.echo()
    else:
        click.secho("4. No handwritten notes", bold=True, fg="green")
        click.echo()


def _monthly_review():
    """Run the monthly review process."""
    _weekly_review()

    click.echo()
    click.secho("Monthly additions:", bold=True)
    click.echo()

    click.secho("5. Archive completed/abandoned projects", bold=True)
    click.echo("   Move completed or abandoned projects to 99_archive/20_projects/")
    click.echo()
    click.pause("   Press any key when done...")
    click.echo()

    click.secho("6. Review governance log", bold=True)
    click.echo("   - Decisions made this month")
    click.echo("   - Risks accepted")
    click.echo("   - Incidents and lessons learned")
    click.echo()
    click.pause("   Press any key when done...")
    click.echo()

    click.secho("7. Scan daily logs for patterns", bold=True)
    click.echo("   - Recurring themes")
    click.echo("   - Energy patterns")
    click.echo("   - What's working, what isn't")
    click.echo()
    click.pause("   Press any key when done...")
    click.echo()

    click.secho("8. System adjustment", bold=True)
    click.echo("   - Are the templates working?")
    click.echo("   - What's causing friction?")
    click.echo("   - Any workflow changes needed?")
    click.echo()
    click.pause("   Press any key to complete review...")
