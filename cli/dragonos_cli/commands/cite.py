"""`dragon cite` -- link notes to Zotero.

Search the Zotero library and get a pasteable Markdown link back into the item
(`zotero://select/...`), so a daily/knowledge note can cite a paper and jump
straight into Zotero. Read-only against the library.
"""

from __future__ import annotations

import shutil
import subprocess

import click

from ..config import DAILY_DIR
from ..data import today_str


def _copy_to_clipboard(text: str) -> bool:
    """Best-effort clipboard copy. Returns True if something took it."""
    for tool in (["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "-b"],
                 ["pbcopy"]):
        if shutil.which(tool[0]):
            try:
                subprocess.run(tool, input=text.encode(), check=True, timeout=5)
                return True
            except (OSError, subprocess.SubprocessError):
                continue
    return False


def _append_to_daily(line: str) -> bool:
    """Append a reference line under today's daily log. False if no log yet."""
    path = DAILY_DIR / f"{today_str()}.md"
    if not path.exists():
        return False
    text = path.read_text()
    if "## References" in text:
        text = text.rstrip() + f"\n{line}\n"
    else:
        text = text.rstrip() + f"\n\n## References\n{line}\n"
    path.write_text(text)
    return True


@click.command("cite")
@click.argument("query", nargs=-1, required=True)
@click.option("--limit", default=8, help="Max matches to show.")
@click.option("--into", type=click.Choice(["daily"]), default=None,
              help="Also append the top match to today's daily log.")
@click.option("--copy/--no-copy", default=True,
              help="Copy the top match's link to the clipboard (default on).")
def cite(query: tuple[str, ...], limit: int, into: str | None, copy: bool):
    """Find a Zotero item and print a Markdown link to it."""
    from ..reading import ZoteroReader

    reader = ZoteroReader()
    if not reader.available():
        click.secho("Zotero isn't connected. Add ZOTERO_LIBRARY_ID / ZOTERO_API_KEY "
                    "to ~/.config/zotero-sync/config.", fg="yellow")
        return

    q = " ".join(query)
    results = reader.search(q, limit=limit)
    if not results:
        click.secho(f"No Zotero matches for “{q}”.", fg="yellow")
        return

    for n, c in enumerate(results, 1):
        head = click.style(f"{n}. {c.title}", bold=(n == 1))
        click.echo(head)
        if c.summary():
            click.echo(f"   {c.summary()}")
        click.echo("   " + click.style(c.markdown(), fg="cyan"))

    top = results[0]
    if copy and _copy_to_clipboard(top.markdown()):
        click.secho("\n✓ Top match copied to clipboard.", fg="green")

    if into == "daily":
        line = f"- {top.markdown()}" + (f" — {top.summary()}" if top.summary() else "")
        if _append_to_daily(line):
            click.secho("✓ Added to today's daily log.", fg="green")
        else:
            click.secho("No daily log yet — run `dragon new` first.", fg="yellow")
