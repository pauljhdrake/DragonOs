"""Read-only Zoho Mail access for the email catch-all capture.

Reads new messages from a dedicated folder (populated by a Zoho filter on the
capture address) so `dragon sync` can pull them into the local inbox. Read-only:
we never modify mail -- de-duplication is tracked locally by message id.

Endpoints (mail host):
- accounts:  GET /api/accounts
- folders:   GET /api/accounts/{accountId}/folders
- messages:  GET /api/accounts/{accountId}/messages/view?folderId=...&limit=...
- content:   GET /api/accounts/{accountId}/folders/{folderId}/messages/{messageId}/content
"""

from __future__ import annotations

import html
import json
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass

from .auth import get_access_token
from .config import ZohoConfig


@dataclass
class MailItem:
    message_id: str
    folder_id: str
    subject: str
    sender: str
    received: str  # epoch ms as returned by Zoho


@dataclass
class Attachment:
    attachment_id: str
    name: str
    size: int  # bytes

    @property
    def is_pdf(self) -> bool:
        return self.name.lower().endswith(".pdf")


def _strip_html(text: str) -> str:
    """Very light HTML -> text for capture bodies."""
    text = re.sub(r"(?is)<(script|style).*?</\1>", "", text)
    text = re.sub(r"(?i)<br\s*/?>", "\n", text)
    text = re.sub(r"(?i)</p>", "\n\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


class ZohoMailProvider:
    def __init__(self, cfg: ZohoConfig):
        self.cfg = cfg
        self._account_id: str | None = None

    def _base(self) -> str:
        return f"https://{self.cfg.mail_host}/api"

    def _get(self, url: str) -> dict:
        token = get_access_token(self.cfg)
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Zoho-oauthtoken {token}",
                "Accept": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode()
        return json.loads(raw) if raw.strip() else {}

    def account_id(self) -> str:
        if self._account_id is None:
            payload = self._get(f"{self._base()}/accounts")
            accounts = payload.get("data", [])
            if not accounts:
                raise RuntimeError("No Zoho Mail accounts returned.")
            primary = next(
                (a for a in accounts if a.get("isDefaultAccount")), accounts[0]
            )
            self._account_id = str(primary["accountId"])
        return self._account_id

    def find_folder_id(self, name: str) -> str | None:
        aid = self.account_id()
        payload = self._get(f"{self._base()}/accounts/{aid}/folders")
        for folder in payload.get("data", []):
            if folder.get("folderName", "").lower() == name.lower():
                return str(folder["folderId"])
        return None

    def list_messages(self, folder_id: str, limit: int = 100) -> list[MailItem]:
        aid = self.account_id()
        query = urllib.parse.urlencode({"folderId": folder_id, "limit": limit})
        payload = self._get(f"{self._base()}/accounts/{aid}/messages/view?{query}")
        items = []
        for m in payload.get("data", []):
            items.append(
                MailItem(
                    message_id=str(m.get("messageId", "")),
                    folder_id=str(m.get("folderId", folder_id)),
                    subject=m.get("subject", "") or "(no subject)",
                    sender=m.get("fromAddress", "") or m.get("sender", ""),
                    received=str(m.get("receivedTime", "")),
                )
            )
        return items

    def list_attachments(self, item: MailItem) -> list[Attachment]:
        aid = self.account_id()
        url = (
            f"{self._base()}/accounts/{aid}/folders/{item.folder_id}"
            f"/messages/{item.message_id}/attachmentinfo"
        )
        data = self._get(url).get("data", {})
        raw = data.get("attachments") if isinstance(data, dict) else data
        out = []
        for a in raw or []:
            out.append(
                Attachment(
                    attachment_id=str(a.get("attachmentId", "")),
                    name=a.get("attachmentName", "") or "",
                    size=int(a.get("attachmentSize", 0) or 0),
                )
            )
        return out

    def download_attachment(self, item: MailItem, att: Attachment) -> bytes:
        """Raw attachment bytes. Needs an octet-stream Accept, so it can't reuse
        the JSON _get helper."""
        aid = self.account_id()
        url = (
            f"{self._base()}/accounts/{aid}/folders/{item.folder_id}"
            f"/messages/{item.message_id}/attachments/{att.attachment_id}"
        )
        token = get_access_token(self.cfg)
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Zoho-oauthtoken {token}",
                "Accept": "application/octet-stream",
            },
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.read()

    def message_content(self, item: MailItem) -> str:
        aid = self.account_id()
        url = (
            f"{self._base()}/accounts/{aid}/folders/{item.folder_id}"
            f"/messages/{item.message_id}/content"
        )
        payload = self._get(url)
        data = payload.get("data", {})
        content = data.get("content", "") if isinstance(data, dict) else ""
        return _strip_html(content) if "<" in content else content.strip()
