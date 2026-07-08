"""Two-way Zoho ToDo (Zoho Mail personal tasks) provider.

Zoho ToDo is the mobile client for Zoho Mail's personal-tasks store. DragonOS is
just another client of that one store -- read + write over REST, no local copy to
sync. Endpoints: /api/tasks/me on the mail host; scope ZohoMail.tasks; no accountId.

Tasks are converted to the existing ``dragonos_cli.tasks.Task`` model so the CLI,
TUI, and briefing consume them unchanged. Method names mirror ``TaskManager`` so
this is a near drop-in backend.
"""

from __future__ import annotations

import datetime as dt
import json
import urllib.request

from ..tasks import Task
from ..utils import parse_date, today_str
from .auth import get_access_token
from .config import ZohoConfig


def _iso_from_ddmmyyyy(value: str) -> str | None:
    try:
        d, m, y = value.split("/")
        return f"{y}-{int(m):02d}-{int(d):02d}"
    except (ValueError, AttributeError):
        return None


def _ddmmyyyy_from_iso(iso: str) -> str:
    y, m, d = iso.split("-")
    return f"{d}/{m}/{y}"


def _to_task(raw: dict) -> Task:
    """Convert a Zoho task dict into a DragonOS Task."""
    due = _iso_from_ddmmyyyy(raw["dueDate"]) if raw.get("dueDate") else None
    status_raw = str(raw.get("status", "")).lower()
    status = "completed" if "complet" in status_raw else "pending"
    return Task(
        title=raw.get("title", ""),
        task_id=str(raw.get("id") or raw.get("taskId") or ""),
        status=status,
        due=due,
    )


def _extract(payload: dict) -> list[dict]:
    """Pull the task list out of Zoho's (variably nested) response."""
    for candidate in (payload, payload.get("data")):
        if isinstance(candidate, dict):
            if isinstance(candidate.get("tasks"), list):
                return candidate["tasks"]
            inner = candidate.get("data")
            if isinstance(inner, dict) and isinstance(inner.get("tasks"), list):
                return inner["tasks"]
            if isinstance(inner, list):
                return inner
    data = payload.get("data")
    return data if isinstance(data, list) else []


class ZohoTasksProvider:
    """Read/write Zoho personal tasks. Fetches once and caches per instance."""

    def __init__(self, cfg: ZohoConfig):
        self.cfg = cfg
        self._cache: list[Task] | None = None

    # -- HTTP -------------------------------------------------------------- #
    def _base(self) -> str:
        return f"https://{self.cfg.mail_host}/api/tasks/me"

    def _request(self, method: str, url: str, body: dict | None = None) -> dict:
        token = get_access_token(self.cfg)
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(
            url,
            data=data,
            method=method,
            headers={
                "Authorization": f"Zoho-oauthtoken {token}",
                "Content-Type": "application/json",
            },
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode()
        return json.loads(raw) if raw.strip() else {}

    def _all(self) -> list[Task]:
        if self._cache is None:
            self._cache = [_to_task(r) for r in _extract(self._request("GET", self._base()))]
        return self._cache

    # -- reads (TaskManager-compatible) ------------------------------------ #
    def get_pending_tasks(self) -> list[Task]:
        return [t for t in self._all() if t.status == "pending"]

    def get_overdue_tasks(self) -> list[Task]:
        return [t for t in self.get_pending_tasks() if t.is_overdue()]

    def get_today_tasks(self) -> list[Task]:
        today = today_str()
        return [t for t in self.get_pending_tasks() if t.due == today]

    def get_upcoming_tasks(self, days: int = 7) -> list[Task]:
        upcoming = []
        for task in self.get_pending_tasks():
            if not task.due:
                continue
            due_date = parse_date(task.due)
            if due_date and 0 < (due_date - dt.date.today()).days <= days:
                upcoming.append(task)
        return sorted(upcoming, key=lambda t: t.due or "9999-12-31")

    def get_task(self, task_id: str) -> Task | None:
        return next((t for t in self._all() if t.id == task_id), None)

    # -- writes ------------------------------------------------------------ #
    def add_task(self, title: str, due: str | None = None, priority: str | None = None) -> Task:
        body: dict = {"title": title}
        if due:
            body["dueDate"] = _ddmmyyyy_from_iso(due)
        if priority:
            body["priority"] = priority
        payload = self._request("POST", self._base(), body)
        self._cache = None
        created = payload.get("data", payload)
        if isinstance(created, dict) and (created.get("id") or created.get("taskId")):
            return _to_task(created)
        return Task(title=title, due=due, status="pending")

    def complete_task(self, task_id: str) -> bool:
        self._request("PUT", f"{self._base()}/{task_id}", {"status": "completed"})
        self._cache = None
        return True

    def delete_task(self, task_id: str) -> bool:
        self._request("DELETE", f"{self._base()}/{task_id}")
        self._cache = None
        return True

    def edit_task(
        self, task_id: str, title: str | None = None, due: str | None = None,
        priority: str | None = None,
    ) -> bool:
        body: dict = {}
        if title:
            body["title"] = title
        if due:
            body["dueDate"] = _ddmmyyyy_from_iso(due)
        if priority:
            body["priority"] = priority
        if body:
            self._request("PUT", f"{self._base()}/{task_id}", body)
            self._cache = None
        return True
