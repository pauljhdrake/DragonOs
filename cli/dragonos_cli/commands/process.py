"""Process command - interactive inbox and handwritten processing."""

from pathlib import Path

import click

from .. import actions
from ..config import (
    DRAGON_EMOJI,
    DRAGONOS_HOME,
    INBOX_DIR,
    ensure_structure,
    get_dragon_display,
    get_editor,
)
from ..utils import get_first_heading, get_title, open_in_editor, read_body


@click.command("process")
@click.argument("target", type=click.Choice(["inbox", "handwritten"]), default="inbox")
def process(target: str):
    """Process inbox or handwritten notes interactively.

    Examples:
        dragon process           # Process inbox (default)
        dragon process inbox     # Process inbox
        dragon process handwritten  # Process handwritten notes
    """
    ensure_structure(DRAGONOS_HOME)

    if target == "inbox":
        _process_inbox()
    else:
        _process_handwritten()


def _process_inbox():
    """Process inbox items interactively."""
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

    items.sort(key=lambda f: f.stat().st_mtime)

    dragon_display = get_dragon_display()
    if dragon_display == "emoji":
        header = f"\n{DRAGON_EMOJI} Processing {len(items)} inbox items\n"
    else:
        header = f"\n📥 Processing {len(items)} inbox items\n"

    click.secho(header, bold=True, fg="cyan")

    for i, item_file in enumerate(items, 1):
        click.secho(f"─" * 50, dim=True)
        click.secho(f"Item {i}/{len(items)}", bold=True)
        click.echo()

        # Show the item
        heading = get_first_heading(item_file)
        body = read_body(item_file)

        click.secho(f"Title: {heading or item_file.stem}", bold=True)
        if body and body != heading:
            # Show first few lines
            preview_lines = body.split("\n")[:5]
            click.echo()
            for line in preview_lines:
                if line.strip():
                    click.echo(f"  {line}")
            if len(body.split("\n")) > 5:
                click.secho("  ...", dim=True)
        click.echo()

        # Ask what to do
        click.echo("What should I do with this?")
        click.echo("  [1] Add as task")
        click.echo("  [2] Create new project")
        click.echo("  [3] Save as knowledge note")
        click.echo("  [4] Add to existing project")
        click.echo("  [5] Archive (move to 99_archive)")
        click.echo("  [6] Delete")
        click.echo("  [7] Skip (keep in inbox)")
        click.echo("  [q] Quit processing")
        click.echo()

        choice = click.prompt("Choice", type=str, default="7")
        title = heading or item_file.stem

        if choice == "q":
            click.echo("\nStopped processing. Remaining items kept in inbox.")
            return

        if choice == "1":
            _inbox_to_task(item_file, title)
        elif choice == "2":
            _inbox_to_project(item_file, title)
        elif choice == "3":
            _inbox_to_knowledge(item_file, title)
        elif choice == "4":
            _inbox_to_existing_project(item_file, title)
        elif choice == "5":
            dest = actions.inbox_archive(item_file)
            click.secho(f"✓ Archived to {dest.name}", fg="green")
        elif choice == "6":
            actions.inbox_delete(item_file)
            click.secho("✓ Deleted", fg="green")
        elif choice == "7":
            click.secho("Skipped", dim=True)
        else:
            click.secho("Invalid choice, skipping", fg="yellow")

        click.echo()

    dragon_display = get_dragon_display()
    if dragon_display == "emoji":
        complete_msg = f"✨ {DRAGON_EMOJI} Inbox processing complete!"
    else:
        complete_msg = "✨ Inbox processing complete!"

    click.secho(complete_msg, fg="green", bold=True)


def _inbox_to_task(item_file: Path, title: str):
    """Convert inbox item to task (routing/file ops in actions.inbox_to_task)."""
    click.echo()
    due_input = click.prompt(
        "Due date? (YYYY-MM-DD, 'tomorrow', 'next week', or leave empty)",
        default="",
        show_default=False,
    )
    task = actions.inbox_to_task(item_file, title, due_input)
    click.secho(f"✓ Added as task (ID: {task.id})", fg="green")
    if task.due:
        click.echo(f"  Due: {task.due}")


def _inbox_to_project(item_file: Path, title: str):
    """Convert inbox item to a new project."""
    project_file = actions.inbox_to_new_project(item_file, title)
    click.secho(f"✓ Created project: {project_file.name}", fg="green")
    if click.confirm("Open project in editor?", default=True):
        open_in_editor(project_file, get_editor())


def _inbox_to_knowledge(item_file: Path, title: str):
    """Convert inbox item to a knowledge note."""
    dest = actions.inbox_to_knowledge(item_file, title)
    click.secho(f"✓ Saved to knowledge: {dest.name}", fg="green")


def _inbox_to_existing_project(item_file: Path, title: str):
    """Add inbox item to an existing project."""
    projects = actions.list_projects()
    if not projects:
        click.echo("No projects exist yet. Create a new project instead.")
        return

    click.echo("\nAvailable projects:")
    for i, proj in enumerate(projects, 1):
        click.echo(f"  [{i}] {get_title(proj)}")

    click.echo()
    choice = click.prompt("Select project (number)", type=int, default=0)
    if choice < 1 or choice > len(projects):
        click.secho("Invalid selection, keeping in inbox", fg="yellow")
        return

    project_file = projects[choice - 1]
    actions.inbox_to_existing_project(item_file, title, project_file)
    click.secho(f"✓ Added to project: {project_file.name}", fg="green")


def _process_handwritten():
    """Show instructions for processing handwritten notes."""
    click.echo("\n📸 Handwritten Notes Processing\n")
    click.echo("DragonOS doesn't auto-extract handwritten notes yet.")
    click.echo("Here's the manual workflow:\n")

    click.echo("1. Take photo in Obsidian on phone:")
    click.echo("   • Open Obsidian mobile")
    click.echo("   • Navigate to 90_handwritten_raw/")
    click.echo("   • Create new note or tap camera icon")
    click.echo("   • Photo syncs via Syncthing")
    click.echo()

    click.echo("2. Process on desktop:")
    click.echo("   • dragon unprocessed  # List unprocessed notes")
    click.echo("   • Open the note with the photo")
    click.echo("   • Extract key points into the note")
    click.echo("   • Add 'processed: true' to frontmatter when done")
    click.echo()

    from ..config import HANDWRITTEN_DIR

    if HANDWRITTEN_DIR.exists():
        unprocessed = []
        from ..utils import read_frontmatter

        for f in HANDWRITTEN_DIR.glob("*.md"):
            if f.name.startswith("_") or f.name == "README.md":
                continue
            if not read_frontmatter(f).get("processed", False):
                unprocessed.append(f)

        if unprocessed:
            click.secho(
                f"You have {len(unprocessed)} unprocessed notes", fg="yellow", bold=True
            )
            click.echo()
            if click.confirm("Open handwritten directory?"):
                editor = get_editor()
                open_in_editor(HANDWRITTEN_DIR, editor)
        else:
            click.secho("All handwritten notes are processed!", fg="green")
    else:
        click.echo("No handwritten notes directory yet.")
