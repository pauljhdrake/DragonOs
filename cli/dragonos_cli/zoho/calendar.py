"""Zoho Calendar REST provider for the DragonOS TUI.

Parses the same event shape the Zoho Calendar API returns (dateandtime.start like
"20260706T110000+0100"). The parser is pure and unit-tested; the HTTP layer wraps
it. Endpoint/verb per Zoho Calendar API v1.
"""

from __future__ import annotations

import datetime as dt
import json
import urllib.parse
import urllib.request
from dataclasses import dataclass

from .auth import get_access_token
from .config import ZohoConfig


@dataclass
class Event:
    title: str
    start: dt.datetime | None
    end: dt.datetime | None
    location: str = ""
    all_day: bool = False

    def time_label(self) -> str:
        if self.all_day or self.start is None:
            return "all day"
        return self.start.strftime("%H:%M")


def _parse_when(value: str) -> tuple[dt.datetime | None, bool]:
    """Parse a Zoho dateandtime string. Returns (datetime, is_date_only)."""
    if not value:
        return None, False
    # All-day events come through as a bare date (yyyyMMdd).
    if "T" not in value:
        try:
            return dt.datetime.strptime(value[:8], "%Y%m%d"), True
        except ValueError:
            return None, True
    try:
        return dt.datetime.strptime(value, "%Y%m%dT%H%M%S%z"), False
    except ValueError:
        # Fall back to a tz-naive parse if the offset is missing.
        try:
            return dt.datetime.strptime(value[:15], "%Y%m%dT%H%M%S"), False
        except ValueError:
            return None, False


def _extract_events(payload: dict) -> list[dict]:
    """Zoho returns {"events": [...]} (sometimes nested under "data")."""
    if isinstance(payload.get("events"), list):
        return payload["events"]
    data = payload.get("data")
    if isinstance(data, dict) and isinstance(data.get("events"), list):
        return data["events"]
    return []


def parse_events(payload: dict) -> list[Event]:
    """Turn a Zoho calendar API response into sorted Event objects."""
    events: list[Event] = []
    for raw in _extract_events(payload):
        when = raw.get("dateandtime") or {}
        start, date_only = _parse_when(when.get("start", ""))
        end, _ = _parse_when(when.get("end", ""))
        events.append(
            Event(
                title=raw.get("title", "(no title)"),
                start=start,
                end=end,
                location=raw.get("location", "") or "",
                all_day=bool(raw.get("isallday")) or date_only,
            )
        )
    events.sort(key=_sort_key)
    return events


def _sort_key(event: Event) -> float:
    """Numeric key so tz-aware (timed) and tz-naive (all-day) starts compare."""
    if event.start is None:
        return float("inf")
    try:
        return event.start.timestamp()
    except (OverflowError, OSError, ValueError):
        return float("inf")


def _epoch_ms(d: dt.date, end_of_day: bool = False) -> int:
    t = dt.time.max if end_of_day else dt.time.min
    return int(dt.datetime.combine(d, t).timestamp() * 1000)


class ZohoCalendarProvider:
    """Fetches events from Zoho Calendar over REST."""

    def __init__(self, cfg: ZohoConfig):
        self.cfg = cfg

    def _get(self, url: str) -> dict:
        token = get_access_token(self.cfg)
        req = urllib.request.Request(
            url, headers={"Authorization": f"Zoho-oauthtoken {token}"}
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode())

    def events_between(self, start: dt.date, end: dt.date) -> list[Event]:
        """Events in [start, end] (inclusive). Max 31-day span per Zoho."""
        rng = json.dumps({"start": _epoch_ms(start), "end": _epoch_ms(end, True)})
        query = urllib.parse.urlencode({"range": rng})
        url = (
            f"https://{self.cfg.calendar_host}/api/v1/calendars/"
            f"{self.cfg.calendar_uid}/events?{query}"
        )
        return parse_events(self._get(url))

    def events_for_today(self) -> list[Event]:
        today = dt.date.today()
        return self.events_between(today, today)


def list_calendars(cfg: ZohoConfig) -> list[dict]:
    """List the user's calendars (uid + name) for setup."""
    provider = ZohoCalendarProvider(cfg)
    url = f"https://{cfg.calendar_host}/api/v1/calendars"
    payload = provider._get(url)
    data = payload.get("data", payload)
    return data.get("calendars", []) if isinstance(data, dict) else []
