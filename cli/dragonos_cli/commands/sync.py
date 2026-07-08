"""`dragon sync` -- pull email-to-self captures from Zoho into the local inbox.

Reads new messages from the DragonInbox folder (filled by a Zoho filter on your
capture address), writes each to 00_inbox/, and remembers imported message ids so
re-runs never duplicate. Read-only against Zoho.
"""

import json
from datetime import datetime

import click

from ..config import DRAGONOS_HOME, INBOX_DIR, META_DIR, ensure_structure

CAPTURE_FOLDER = "DragonInbox"
_SEEN_FILE = META_DIR / "synced_mail.json"


def _load_seen() -> set[str]:
    if not _SEEN_FILE.exists():
        return set()
    try:
        return set(json.loads(_SEEN_FILE.read_text()).get("seen", []))
    except (json.JSONDecodeError, OSError):
        return set()


def _save_seen(seen: set[str]) -> None:
    META_DIR.mkdir(parents=True, exist_ok=True)
    _SEEN_FILE.write_text(json.dumps({"seen": sorted(seen)}, indent=2))


def _write_capture(item, body: str) -> None:
    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    path = INBOX_DIR / f"mail_{item.message_id}.md"
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    path.write_text(
        f"# {item.subject}\n\n{body}\n\n---\n"
        f"*Captured via email from {item.sender} · synced {stamp}*\n"
    )


@click.command("sync")
@click.option("--folder", default=CAPTURE_FOLDER, help="Zoho folder to pull from.")
@click.option("--limit", default=100, help="Max messages to check.")
def sync(folder: str, limit: int):
    """Pull email captures from Zoho into the inbox."""
    ensure_structure(DRAGONOS_HOME)

    from ..zoho.config import ZohoConfig, is_configured

    if not is_configured():
        click.secho("Zoho isn't connected. Run: dragon zoho auth", fg="yellow")
        return

    from ..zoho.mail import ZohoMailProvider

    provider = ZohoMailProvider(ZohoConfig.load())

    try:
        folder_id = provider.find_folder_id(folder)
    except Exception as exc:
        click.secho(f"✗ Couldn't reach Zoho Mail: {exc}", fg="red")
        return

    if not folder_id:
        click.secho(f"No '{folder}' folder found in Zoho.", fg="yellow")
        click.echo(
            "Set up capture first:\n"
            f"  1. Create a folder called '{folder}' in Zoho Mail.\n"
            "  2. Add a filter: To contains your capture address "
            "-> move to that folder.\n"
            "  3. Email that address, then re-run: dragon sync"
        )
        return

    try:
        items = provider.list_messages(folder_id, limit=limit)
    except Exception as exc:
        click.secho(f"✗ Couldn't list messages: {exc}", fg="red")
        return

    seen = _load_seen()
    new_items = [i for i in items if i.message_id and i.message_id not in seen]

    if not new_items:
        click.echo(f"Up to date — nothing new in {folder}.")
        return

    imported = 0
    for item in new_items:
        try:
            body = provider.message_content(item)
        except Exception as exc:
            click.secho(f"  ⚠ skipped '{item.subject[:40]}': {exc}", fg="yellow")
            continue
        _write_capture(item, body)
        seen.add(item.message_id)
        imported += 1
        click.echo(f"  + {item.subject[:60]}")

    _save_seen(seen)
    click.secho(f"\n✓ Imported {imported} capture(s) into the inbox.", fg="green")
