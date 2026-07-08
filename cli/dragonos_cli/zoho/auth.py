"""Zoho OAuth for DragonOS -- self-client refresh-token flow (stdlib only).

Flow:
1. One-time (via `dragon zoho auth`): exchange a self-client grant code for a
   long-lived refresh token, stored in zoho.json.
2. At runtime: exchange the refresh token for a short-lived access token, cached
   in zoho_token.json until it is about to expire.
"""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request

from .config import TOKEN_CACHE_PATH, ZohoConfig, config_dir

_TOKEN_URL = "https://{host}/oauth/v2/token"
_EXPIRY_SKEW = 120  # refresh a bit early


class ZohoAuthError(RuntimeError):
    """Raised when a token exchange fails."""


def _post_token(host: str, params: dict) -> dict:
    data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(_TOKEN_URL.format(host=host), data=data)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode())
    except urllib.error.URLError as exc:  # network / TLS
        raise ZohoAuthError(f"Token request failed: {exc}") from exc

    if "error" in payload:
        raise ZohoAuthError(f"Zoho OAuth error: {payload['error']}")
    return payload


def exchange_grant_code(
    accounts_host: str, client_id: str, client_secret: str, grant_code: str
) -> str:
    """Exchange a one-time self-client grant code for a refresh token."""
    payload = _post_token(
        accounts_host,
        {
            "grant_type": "authorization_code",
            "client_id": client_id,
            "client_secret": client_secret,
            "code": grant_code,
        },
    )
    refresh_token = payload.get("refresh_token")
    if not refresh_token:
        raise ZohoAuthError(
            "No refresh_token in response -- the grant code may be expired or "
            "already used (they are single-use and last ~10 minutes)."
        )
    return refresh_token


def get_access_token(cfg: ZohoConfig) -> str:
    """Return a valid access token, refreshing and caching as needed."""
    cached = _read_cache()
    if cached and cached.get("expires_at", 0) > time.time() + _EXPIRY_SKEW:
        return cached["access_token"]

    payload = _post_token(
        cfg.accounts_host,
        {
            "grant_type": "refresh_token",
            "refresh_token": cfg.refresh_token,
            "client_id": cfg.client_id,
            "client_secret": cfg.client_secret,
        },
    )
    access_token = payload.get("access_token")
    if not access_token:
        raise ZohoAuthError("No access_token returned when refreshing.")

    expires_in = int(payload.get("expires_in", 3600))
    _write_cache({"access_token": access_token, "expires_at": time.time() + expires_in})
    return access_token


def _read_cache() -> dict | None:
    if not TOKEN_CACHE_PATH.exists():
        return None
    try:
        return json.loads(TOKEN_CACHE_PATH.read_text())
    except json.JSONDecodeError:
        return None


def _write_cache(data: dict) -> None:
    config_dir().mkdir(parents=True, exist_ok=True)
    TOKEN_CACHE_PATH.write_text(json.dumps(data))
    TOKEN_CACHE_PATH.chmod(0o600)
