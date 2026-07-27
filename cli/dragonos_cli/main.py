"""Main entry point for DragonOS CLI."""

import click

from .commands.brief import brief
from .commands.briefing import briefing
from .commands.capture import add
from .commands.cite import cite
from .commands.daily import log, new, today
from .commands.process import process
from .commands.review import inbox, projects, review, stale, unprocessed
from .commands.sync import sync
from .commands.tasks import task
from .commands.tui import tui
from .commands.zoho import zoho


@click.group(invoke_without_command=True)
@click.pass_context
def cli(ctx):
    """DragonOS - A local-first personal operating system.

    Run without arguments to see the daily briefing.
    """
    if ctx.invoked_subcommand is None:
        ctx.invoke(briefing)


# Register commands
cli.add_command(new)
cli.add_command(today)
cli.add_command(log)
cli.add_command(add)
cli.add_command(task)
cli.add_command(process)
cli.add_command(inbox)
cli.add_command(projects)
cli.add_command(stale)
cli.add_command(unprocessed)
cli.add_command(review)
cli.add_command(tui)
cli.add_command(zoho)
cli.add_command(brief)
cli.add_command(sync)
cli.add_command(cite)


def main():
    """Entry point for the CLI."""
    cli()


if __name__ == "__main__":
    main()
