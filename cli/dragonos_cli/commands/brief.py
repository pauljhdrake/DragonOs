"""`dragon brief` -- generate today's synthesised briefing."""

import click

from ..brief.context import gather_context
from ..brief.engine import (
    generate,
    latest_briefing,
    render_fallback,
    write_briefing,
)
from ..brief.providers import LLMProviderError, get_llm_provider
from ..config import DRAGONOS_HOME, ensure_structure


@click.command("brief")
@click.option("--no-llm", is_flag=True, help="Rule-based briefing, no LLM call.")
@click.option("--show", is_flag=True, help="Print today's existing briefing and exit.")
@click.option("--print", "print_only", is_flag=True, help="Print instead of writing.")
def brief(no_llm: bool, show: bool, print_only: bool):
    """Generate today's briefing from local data (and Zoho, if connected)."""
    ensure_structure(DRAGONOS_HOME)

    if show:
        existing = latest_briefing()
        if not existing:
            click.echo("No briefing for today yet. Run: dragon brief")
            return
        click.echo(existing[1])
        return

    ctx = gather_context()

    if no_llm:
        text = render_fallback(ctx)
    else:
        try:
            provider = get_llm_provider()
            click.secho(f"Synthesising briefing via {provider.name}…", dim=True)
            text = generate(provider, ctx)
        except LLMProviderError as exc:
            click.secho(f"⚠ {exc}", fg="yellow")
            click.secho("Falling back to a rule-based briefing.", dim=True)
            text = render_fallback(ctx)

    if print_only:
        click.echo(text)
        return

    path = write_briefing(text)
    click.echo()
    click.echo(text)
    click.echo()
    click.secho(f"Saved to {path}", dim=True)
