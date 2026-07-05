"""Capture command - add items to inbox."""

import click

from ..actions import capture_to_inbox


@click.command("add")
@click.argument("text", nargs=-1, required=True)
def add(text: tuple[str, ...]):
    """Add an item to the inbox.

    Example: dragon add This is a quick thought
    """
    content = " ".join(text)
    capture_to_inbox(content)
    click.echo(f"Added to inbox: {content[:50]}{'...' if len(content) > 50 else ''}")
