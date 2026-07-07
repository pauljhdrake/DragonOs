"""Gather the raw material for a briefing from local files (and Zoho, if set up)."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

from ..config import META_DIR
from ..data import (
    get_due_soon,
    get_inbox_items,
    get_stale_projects,
    get_today_focus,
    get_unprocessed_handwritten,
    today_log_exists,
)
from ..tasks import TaskManager
from ..utils import friendly_age, is_review_due


@dataclass
class BriefingContext:
    date: dt.date
    focus: str | None
    log_exists: bool
    overdue: list[tuple[str, str]] = field(default_factory=list)  # (title, due)
    today_tasks: list[tuple[str, str]] = field(default_factory=list)
    upcoming: list[tuple[str, str]] = field(default_factory=list)
    no_due: list[str] = field(default_factory=list)
    inbox: list[tuple[str, str]] = field(default_factory=list)  # (title, age)
    attention: list[str] = field(default_factory=list)
    calendar: list[str] = field(default_factory=list)  # rendered event lines
    calendar_status: str = "not connected"

    @property
    def weekday(self) -> str:
        return self.date.strftime("%A")


def _calendar_lines() -> tuple[list[str], str]:
    """Return (event lines, status). Empty + 'not connected' when Zoho isn't set up."""
    try:
        from ..zoho.config import is_configured
    except Exception:
        return [], "not connected"
    if not is_configured():
        return [], "not connected"
    try:
        from ..zoho.calendar import ZohoCalendarProvider
        from ..zoho.config import ZohoConfig

        events = ZohoCalendarProvider(ZohoConfig.load()).events_for_today()
    except Exception as exc:  # network/auth issues shouldn't break the briefing
        return [], f"error: {exc}"
    lines = []
    for ev in events:
        loc = f" @ {ev.location}" if ev.location else ""
        lines.append(f"{ev.time_label()} {ev.title}{loc}")
    return lines, "connected"


def gather_context() -> BriefingContext:
    tm = TaskManager(META_DIR)
    ctx = BriefingContext(
        date=dt.date.today(),
        focus=get_today_focus(),
        log_exists=today_log_exists(),
    )

    ctx.overdue = [(t.title, t.due or "") for t in tm.get_overdue_tasks()]
    ctx.today_tasks = [(t.title, t.due or "") for t in tm.get_today_tasks()]
    ctx.upcoming = [(t.title, t.due or "") for t in tm.get_upcoming_tasks(days=7)]
    ctx.no_due = [t.title for t in tm.get_pending_tasks() if not t.due]
    ctx.inbox = [(title, friendly_age(age)) for title, age in get_inbox_items(limit=10)]

    weekly_due, weekly_over = is_review_due(META_DIR, "weekly")
    if weekly_due:
        ctx.attention.append(
            f"Weekly review overdue ({weekly_over}d)" if weekly_over else "Weekly review due"
        )
    monthly_due, monthly_over = is_review_due(META_DIR, "monthly")
    if monthly_due:
        ctx.attention.append(
            f"Monthly review overdue ({monthly_over}d)" if monthly_over else "Monthly review due"
        )
    for path, due in get_due_soon(days=3):
        ctx.attention.append(f"Project due {due}: {path.stem}")
    unprocessed = get_unprocessed_handwritten()
    if unprocessed:
        ctx.attention.append(f"{unprocessed} unprocessed handwritten notes")
    stale = get_stale_projects()
    if len(stale) >= 2:
        ctx.attention.append(f"{len(stale)} stale projects")

    ctx.calendar, ctx.calendar_status = _calendar_lines()
    return ctx


def render_context_block(ctx: BriefingContext) -> str:
    """Plain-text rendering of the context, used both in the LLM prompt and fallback."""
    lines = [f"Date: {ctx.date.isoformat()} ({ctx.weekday})", ""]

    lines.append(f"CALENDAR ({ctx.calendar_status}):")
    lines += [f"  {l}" for l in ctx.calendar] or ["  (none)"]
    lines.append("")

    lines.append("FOCUS:")
    if ctx.focus:
        lines.append(f"  {ctx.focus}")
    elif ctx.log_exists:
        lines.append("  (not set)")
    else:
        lines.append("  (today's log not created yet)")
    lines.append("")

    lines.append("TASKS:")
    for label, items in (
        ("overdue", ctx.overdue), ("due today", ctx.today_tasks), ("upcoming", ctx.upcoming)
    ):
        for title, due in items:
            lines.append(f"  [{label}] {title}" + (f" (due {due})" if due else ""))
    for title in ctx.no_due:
        lines.append(f"  [no due date] {title}")
    if not (ctx.overdue or ctx.today_tasks or ctx.upcoming or ctx.no_due):
        lines.append("  (none)")
    lines.append("")

    lines.append("INBOX (unprocessed captures):")
    lines += [f"  {t} ({age})" for t, age in ctx.inbox] or ["  (empty)"]
    lines.append("")

    lines.append("ATTENTION:")
    lines += [f"  {a}" for a in ctx.attention] or ["  (nothing flagged)"]
    return "\n".join(lines)
