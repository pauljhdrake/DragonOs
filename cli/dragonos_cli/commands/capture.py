"""Capture command - add items to inbox."""

from datetime import datetime
from pathlib import Path

import click

from ..config import DRAGONOS_HOME, INBOX_DIR, ensure_structure


def generate_filename() -> str:
    """Generate a unique filename based on timestamp."""
    return datetime.now().strftime("%Y%m%d_%H%M%S")


@click.command("add")
@click.argument("text", nargs=-1, required=True)
def add(text: tuple[str, ...]):
    """Add an item to the inbox.

    Example: dragon add This is a quick thought
    """
    ensure_structure(DRAGONOS_HOME)

    content = " ".join(text)
    timestamp = datetime.now()
    filename = timestamp.strftime("%Y%m%d_%H%M%S")
    date_str = timestamp.strftime("%Y-%m-%d %H:%M")

    # Create the inbox item
    inbox_file = INBOX_DIR / f"{filename}.md"

    file_content = f"""# {content}

---
*Captured: {date_str}*
"""

    inbox_file.write_text(file_content)

    click.echo(f"Added to inbox: {content[:50]}{'...' if len(content) > 50 else ''}")
