"""Read-only view of the Zotero library for the briefing.

DragonOS is a Zotero *reader* only (see docs/session-plan-2026-07-26.md). It reads
the **Zotero Web API** -- the same cloud library `~/.local/bin/zotero-ingest` writes
to -- so the briefing always reflects the current library and works fully headless
(the Zotero desktop app need not be running or synced). It never writes; ingestion
is the filing system's job.

Credentials come from the same place as the outlet: env (ZOTERO_LIBRARY_ID /
ZOTERO_API_KEY) or ~/.config/zotero-sync/config (0600). No key -> reading is simply
absent from the briefing.

Surfaces two strands:
  - recently added  (by dateAdded, last N days)
  - a curated "To Read" collection
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

CONFIG_FILE = Path.home() / ".config" / "zotero-sync" / "config"
API_ROOT = "https://api.zotero.org"
DEFAULT_TOREAD_COLLECTION = "To Read"
_SKIP_TYPES = {"attachment", "note", "annotation"}
_TIMEOUT = 8


@dataclass
class ReadingItem:
    title: str
    item_type: str  # 'journalArticle', 'document', ...
    date_added: str  # 'YYYY-MM-DD'

    @property
    def kind(self) -> str:
        """A human label: paper vs document vs ..."""
        return {"journalArticle": "paper", "conferencePaper": "paper",
                "document": "document", "report": "document",
                "book": "book", "bookSection": "chapter",
                "thesis": "thesis"}.get(self.item_type, "item")


@dataclass
class Citation:
    key: str
    title: str
    item_type: str
    creators: list[str] = field(default_factory=list)  # surnames, in order
    year: str = ""
    container: str = ""  # journal / book / publisher

    def select_link(self) -> str:
        """A zotero://select URI that opens this item in the Zotero app."""
        return f"zotero://select/library/items/{self.key}"

    def authors_short(self) -> str:
        if not self.creators:
            return ""
        if len(self.creators) == 1:
            return self.creators[0]
        if len(self.creators) == 2:
            return f"{self.creators[0]} & {self.creators[1]}"
        return f"{self.creators[0]} et al."

    def summary(self) -> str:
        """Human one-liner: 'Lo et al., J Plast … (2012)'."""
        bits = [self.authors_short()] if self.creators else []
        if self.container:
            bits.append(self.container)
        line = ", ".join(bits)
        if self.year:
            line = f"{line} ({self.year})" if line else f"({self.year})"
        return line

    def markdown(self) -> str:
        """A pasteable Markdown link back into Zotero."""
        return f"[{self.title}]({self.select_link()})"


def _load_creds() -> tuple[str, str] | None:
    """(library_id, api_key) from env or the 0600 config file, else None."""
    cfg: dict[str, str] = {}
    if CONFIG_FILE.exists():
        try:
            for raw in CONFIG_FILE.read_text().splitlines():
                raw = raw.strip()
                if raw and not raw.startswith("#") and "=" in raw:
                    k, v = raw.split("=", 1)
                    cfg[k.strip()] = v.strip().strip('"').strip("'")
        except OSError:
            pass
    lib = os.environ.get("ZOTERO_LIBRARY_ID") or cfg.get("ZOTERO_LIBRARY_ID")
    key = os.environ.get("ZOTERO_API_KEY") or cfg.get("ZOTERO_API_KEY")
    if lib and key:
        return lib, key
    return None


def _toread_name() -> str:
    return os.environ.get("DRAGONOS_ZOTERO_TOREAD", DEFAULT_TOREAD_COLLECTION)


class ZoteroReader:
    """Read-only, best-effort. Any failure (no key, offline, API error) yields
    empty lists -- reading must never break the briefing."""

    def __init__(self, creds: tuple[str, str] | None = None):
        self._creds = creds if creds is not None else _load_creds()

    def available(self) -> bool:
        return self._creds is not None

    def _get(self, path: str, params: dict) -> list[dict]:
        if not self._creds:
            return []
        lib, key = self._creds
        url = f"{API_ROOT}/users/{lib}/{path}?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"Zotero-API-Key": key})
        try:
            with urllib.request.urlopen(req, timeout=_TIMEOUT) as resp:
                return json.load(resp)
        except Exception:
            return []

    @staticmethod
    def _to_items(raw: list[dict]) -> list[ReadingItem]:
        out = []
        for it in raw:
            d = it.get("data", {})
            itype = d.get("itemType", "")
            if itype in _SKIP_TYPES:
                continue
            out.append(ReadingItem(
                title=d.get("title") or "(untitled)",
                item_type=itype,
                date_added=(d.get("dateAdded") or "")[:10],
            ))
        return out

    def recent(self, days: int = 14, limit: int = 10) -> list[ReadingItem]:
        cutoff = (dt.date.today() - dt.timedelta(days=days)).isoformat()
        # Over-fetch a little so client-side type/date filtering still fills `limit`.
        raw = self._get("items/top", {
            "sort": "dateAdded", "direction": "desc", "limit": limit + 5,
        })
        items = [i for i in self._to_items(raw) if i.date_added >= cutoff]
        return items[:limit]

    def _collection_key(self, name: str) -> str | None:
        for c in self._get("collections", {"limit": 100}):
            if c.get("data", {}).get("name") == name:
                return c.get("key")
        return None

    def to_read(self, limit: int = 15) -> list[ReadingItem]:
        key = self._collection_key(_toread_name())
        if not key:
            return []
        raw = self._get(f"collections/{key}/items/top", {
            "sort": "dateAdded", "direction": "desc", "limit": limit,
        })
        return self._to_items(raw)[:limit]

    def search(self, query: str, limit: int = 8) -> list[Citation]:
        """Search the library (title / creator / year) for citation linking."""
        raw = self._get("items", {
            "q": query, "qmode": "titleCreatorYear",
            "itemType": "-attachment", "limit": limit,
        })
        out = []
        for it in raw:
            d = it.get("data", {})
            if d.get("itemType") in _SKIP_TYPES:
                continue
            creators = [
                html.unescape(c.get("lastName") or c.get("name") or "")
                for c in d.get("creators", [])
                if c.get("creatorType", "author") == "author"
            ]
            m = re.search(r"\d{4}", d.get("date", "") or "")
            out.append(Citation(
                key=it.get("key", ""),
                title=html.unescape(d.get("title") or "(untitled)"),
                item_type=d.get("itemType", ""),
                creators=[c for c in creators if c],
                year=m.group(0) if m else "",
                container=html.unescape(
                    d.get("publicationTitle") or d.get("bookTitle")
                    or d.get("publisher") or ""
                ),
            ))
        return out
