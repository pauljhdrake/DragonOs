"""Daily log commands - new, today."""

from pathlib import Path

import click

from ..config import DAILY_DIR, DRAGONOS_HOME, ensure_structure, get_editor
from ..utils import open_in_editor, today_str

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


@click.command("new")
@click.option("--no-edit", is_flag=True, help="Create without opening editor")
def new(no_edit: bool):
    """Create today's daily log."""
    ensure_structure(DRAGONOS_HOME)

    today = today_str()
    daily_file = DAILY_DIR / f"{today}.md"

    if daily_file.exists():
        click.echo(f"Today's log already exists: {daily_file}")
        if not no_edit:
            editor = get_editor()
            open_in_editor(daily_file, editor)
        return

    # Create from template
    content = DAILY_TEMPLATE.format(date=today)
    daily_file.write_text(content)

    click.echo(f"Created: {daily_file}")

    if not no_edit:
        editor = get_editor()
        open_in_editor(daily_file, editor)


@click.command("today")
@click.option(
    "--print", "print_only", is_flag=True, help="Print path instead of opening"
)
def today(print_only: bool):
    """Open today's daily log."""
    ensure_structure(DRAGONOS_HOME)

    today_date = today_str()
    daily_file = DAILY_DIR / f"{today_date}.md"

    if not daily_file.exists():
        click.echo("No daily log for today. Creating one...")
        content = DAILY_TEMPLATE.format(date=today_date)
        daily_file.write_text(content)
        click.echo(f"Created: {daily_file}")

    if print_only:
        click.echo(daily_file)
    else:
        editor = get_editor()
        open_in_editor(daily_file, editor)
