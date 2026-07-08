"""Launch the DragonOS terminal dashboard."""

import click


@click.command("tui")
def tui():
    """Open the DragonOS dashboard (Textual TUI)."""
    # Imported lazily so the rest of the CLI works without textual installed.
    from ..tui.app import run

    run()
