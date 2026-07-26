"""`dragon sync` -- pull email-to-self captures from Zoho into the local inbox.

Reads new messages from the DragonInbox folder (filled by a Zoho filter on your
capture address), writes each to 00_inbox/, and remembers imported message ids so
re-runs never duplicate. Read-only against Zoho.
"""

import json
import os
from datetime import datetime
from pathlib import Path

import click

from ..config import DRAGONOS_HOME, INBOX_DIR, META_DIR, ensure_structure

CAPTURE_FOLDER = "DragonInbox"
_SEEN_FILE = META_DIR / "synced_mail.json"

# The filing-system article funnel (same folder clean-downloads fills and
# zotero-ingest empties). PDFs emailed to the capture address land here so they
# reach Zotero, rather than becoming inert markdown captures. Override for tests.
ARTICLE_FUNNEL = Path(
    os.environ.get("DRAGONOS_ARTICLE_FUNNEL", Path.home() / "Inbox" / "Articles")
).expanduser()

# Below this many characters of body text, a message with PDF attachments is
# treated as "just the PDF" -- funnel it, skip the redundant inbox note.
_TRIVIAL_BODY = 20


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


def _write_capture(item, body: str, funneled: list[str] | None = None) -> None:
    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    path = INBOX_DIR / f"mail_{item.message_id}.md"
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    note = ""
    if funneled:
        listing = "\n".join(f"- {n}" for n in funneled)
        note = f"\n\n**Sent to the reading funnel (→ Zotero):**\n{listing}"
    path.write_text(
        f"# {item.subject}\n\n{body}{note}\n\n---\n"
        f"*Captured via email from {item.sender} · synced {stamp}*\n"
    )


def _funnel_pdf(name: str, data: bytes) -> None:
    """Write a PDF attachment into the article funnel, avoiding name clashes."""
    ARTICLE_FUNNEL.mkdir(parents=True, exist_ok=True)
    safe = name.replace("/", "_").strip() or "attachment.pdf"
    target = ARTICLE_FUNNEL / safe
    if target.exists():
        target = ARTICLE_FUNNEL / f"{target.stem}_{abs(hash(data)) % 10**6}{target.suffix}"
    target.write_bytes(data)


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

    captured = 0
    funneled_total = 0
    for item in new_items:
        try:
            body = provider.message_content(item)
        except Exception as exc:
            click.secho(f"  ⚠ skipped '{item.subject[:40]}': {exc}", fg="yellow")
            continue

        # Funnel any PDF attachments into the reading pipeline (→ Zotero).
        funneled: list[str] = []
        try:
            for att in provider.list_attachments(item):
                if not att.is_pdf:
                    continue
                try:
                    _funnel_pdf(att.name, provider.download_attachment(item, att))
                    funneled.append(att.name)
                except Exception as exc:
                    click.secho(f"  ⚠ attachment '{att.name[:40]}': {exc}", fg="yellow")
        except Exception as exc:  # attachment listing shouldn't sink the capture
            click.secho(f"  ⚠ couldn't check attachments on '{item.subject[:30]}': {exc}",
                        fg="yellow")

        # A message that is *just* a PDF needs no redundant inbox note.
        pure_pdf = funneled and len(body.strip()) < _TRIVIAL_BODY
        if not pure_pdf:
            _write_capture(item, body, funneled)
            captured += 1
            click.echo(f"  + {item.subject[:60]}")
        for name in funneled:
            funneled_total += 1
            click.echo(f"  📄→Zotero  {name[:56]}")

        seen.add(item.message_id)

    _save_seen(seen)
    summary = f"\n✓ {captured} capture(s) into the inbox"
    if funneled_total:
        summary += f", {funneled_total} PDF(s) → reading funnel"
    click.secho(summary + ".", fg="green")
