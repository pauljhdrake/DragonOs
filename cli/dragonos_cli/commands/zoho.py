"""`dragon zoho` -- set up and check the Zoho Calendar connection for the TUI."""

import click

from ..zoho.auth import ZohoAuthError, exchange_grant_code
from ..zoho.calendar import ZohoCalendarProvider, list_calendars
from ..zoho.config import (
    ACCOUNTS_HOST,
    DEFAULT_REGION,
    SCOPES,
    ZohoConfig,
    is_configured,
)


@click.group("zoho")
def zoho():
    """Connect DragonOS's TUI to your Zoho Calendar."""


@zoho.command("auth")
def auth():
    """Run the one-time self-client setup."""
    click.secho("Zoho Calendar setup for DragonOS", bold=True)
    click.echo()
    click.echo("1. Go to the Zoho API Console: https://api-console.zoho.eu/")
    click.echo("2. Create a 'Self Client' and copy its Client ID and Client Secret.")
    click.echo("3. On the 'Generate Code' tab, enter this scope (calendar + tasks + mail):")
    click.secho(f"      {SCOPES}", fg="cyan")
    click.echo("   pick a duration, generate, and copy the grant code (valid ~10 min).")
    click.echo()

    region = click.prompt(
        f"Region ({'/'.join(ACCOUNTS_HOST)})", default=DEFAULT_REGION
    ).strip()
    if region not in ACCOUNTS_HOST:
        click.secho(f"Unknown region '{region}', using {DEFAULT_REGION}.", fg="yellow")
        region = DEFAULT_REGION

    client_id = click.prompt("Client ID").strip()
    client_secret = click.prompt("Client Secret").strip()
    grant_code = click.prompt("Grant code").strip()

    accounts_host = ACCOUNTS_HOST[region]
    try:
        refresh_token = exchange_grant_code(
            accounts_host, client_id, client_secret, grant_code
        )
    except ZohoAuthError as exc:
        click.secho(f"✗ {exc}", fg="red")
        raise SystemExit(1)

    # Build a config with the refresh token so we can list calendars to pick one.
    cfg = ZohoConfig(
        client_id=client_id,
        client_secret=client_secret,
        refresh_token=refresh_token,
        calendar_uid="",
        region=region,
        scopes=SCOPES,
    )

    try:
        calendars = list_calendars(cfg)
    except (ZohoAuthError, OSError) as exc:
        click.secho(f"✗ Could not list calendars: {exc}", fg="red")
        raise SystemExit(1)

    if not calendars:
        click.secho("No calendars found on the account.", fg="red")
        raise SystemExit(1)

    click.echo()
    click.secho("Which calendar should the dashboard show?", bold=True)
    for i, cal in enumerate(calendars):
        default_mark = " (default)" if cal.get("isdefault") else ""
        click.echo(f"  [{i}] {cal.get('name', '?')}{default_mark}")
    idx = click.prompt("Calendar", type=int, default=0)
    cfg.calendar_uid = calendars[max(0, min(idx, len(calendars) - 1))].get("uid", "")

    cfg.save()
    click.secho("\n✓ Saved. The Calendar card will now show live Zoho events.", fg="green")
    click.echo("  Try it: dragon tui   (or check: dragon zoho status)")


@zoho.command("status")
def status():
    """Show connection status and today's events."""
    if not is_configured():
        click.secho("Zoho is not connected.", fg="yellow")
        click.echo("  Run: dragon zoho auth")
        return

    cfg = ZohoConfig.load()
    click.secho("Zoho connected", fg="green", bold=True)
    click.echo(f"  Region: {cfg.region}")
    click.echo(f"  Calendar UID: {cfg.calendar_uid}")

    try:
        events = ZohoCalendarProvider(cfg).events_for_today()
    except (ZohoAuthError, OSError) as exc:
        click.secho(f"✗ Fetch failed: {exc}", fg="red")
        return

    click.echo()
    if not events:
        click.echo("Today: nothing scheduled.")
        return
    click.secho("Today:", bold=True)
    for ev in events:
        loc = f"  @ {ev.location}" if ev.location else ""
        click.echo(f"  {ev.time_label()}  {ev.title}{loc}")
