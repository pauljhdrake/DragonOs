"""Zoho credentials + region configuration for DragonOS.

Stored as JSON at ~/.config/dragonos/zoho.json (0600). Not committed, not in the
DragonOS data tree -- these are secrets.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

# Region -> host mapping. Paul's account is on the EU data centre.
ACCOUNTS_HOST = {
    "eu": "accounts.zoho.eu",
    "com": "accounts.zoho.com",
    "in": "accounts.zoho.in",
    "com.au": "accounts.zoho.com.au",
    "jp": "accounts.zoho.jp",
}
CALENDAR_HOST = {
    "eu": "calendar.zoho.eu",
    "com": "calendar.zoho.com",
    "in": "calendar.zoho.in",
    "com.au": "calendar.zoho.com.au",
    "jp": "calendar.zoho.jp",
}
MAIL_HOST = {
    "eu": "mail.zoho.eu",
    "com": "mail.zoho.com",
    "in": "mail.zoho.in",
    "com.au": "mail.zoho.com.au",
    "jp": "mail.zoho.jp",
}

DEFAULT_REGION = "eu"

# One re-auth grants everything DragonOS needs: calendar (read), tasks (two-way
# via Zoho ToDo), and mail (read, for the email catch-all capture).
SCOPES = ",".join(
    [
        "ZohoCalendar.event.READ",
        "ZohoCalendar.calendar.READ",
        "ZohoMail.tasks.ALL",
        "ZohoMail.accounts.READ",
        "ZohoMail.messages.READ",
        "ZohoMail.folders.READ",
    ]
)


def config_dir() -> Path:
    """~/.config/dragonos (respects XDG_CONFIG_HOME)."""
    base = os.environ.get("XDG_CONFIG_HOME")
    root = Path(base) if base else Path.home() / ".config"
    return root / "dragonos"


CONFIG_PATH = config_dir() / "zoho.json"
TOKEN_CACHE_PATH = config_dir() / "zoho_token.json"


@dataclass
class ZohoConfig:
    client_id: str
    client_secret: str
    refresh_token: str
    calendar_uid: str
    region: str = DEFAULT_REGION
    scopes: str = ""

    @property
    def accounts_host(self) -> str:
        return ACCOUNTS_HOST.get(self.region, ACCOUNTS_HOST[DEFAULT_REGION])

    @property
    def calendar_host(self) -> str:
        return CALENDAR_HOST.get(self.region, CALENDAR_HOST[DEFAULT_REGION])

    @property
    def mail_host(self) -> str:
        return MAIL_HOST.get(self.region, MAIL_HOST[DEFAULT_REGION])

    def save(self) -> None:
        config_dir().mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_text(json.dumps(asdict(self), indent=2))
        os.chmod(CONFIG_PATH, 0o600)
        # Creds/scopes changed -> drop any cached access token so the next call
        # mints a fresh one with the new scope (else re-auth silently no-ops for
        # up to an hour).
        TOKEN_CACHE_PATH.unlink(missing_ok=True)

    @classmethod
    def load(cls) -> "ZohoConfig | None":
        if not CONFIG_PATH.exists():
            return None
        try:
            data = json.loads(CONFIG_PATH.read_text())
            return cls(
                client_id=data["client_id"],
                client_secret=data["client_secret"],
                refresh_token=data["refresh_token"],
                calendar_uid=data["calendar_uid"],
                region=data.get("region", DEFAULT_REGION),
                scopes=data.get("scopes", ""),
            )
        except (json.JSONDecodeError, KeyError):
            return None


def is_configured() -> bool:
    """True if a usable Zoho config exists on disk (calendar-capable)."""
    cfg = ZohoConfig.load()
    return cfg is not None and all(
        (cfg.client_id, cfg.client_secret, cfg.refresh_token, cfg.calendar_uid)
    )


def tasks_configured() -> bool:
    """True if the granted token includes the Zoho Mail tasks scope."""
    cfg = ZohoConfig.load()
    return (
        cfg is not None
        and bool(cfg.refresh_token)
        and "ZohoMail.tasks" in (cfg.scopes or "")
    )
