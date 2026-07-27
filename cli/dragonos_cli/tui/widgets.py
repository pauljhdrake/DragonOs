"""Dashboard widget cards for the DragonOS TUI.

Each card carries the ``card`` CSS class and a ``refresh_data`` method. Static
cards (Calendar, Focus, Attention) subclass :class:`DragonCard`; the Tasks and
Inbox cards are interactive :class:`~textual.widgets.OptionList` subclasses with
keys scoped to the focused card (Phase B).
"""

from __future__ import annotations

from pathlib import Path

from rich.text import Text
from textual import work
from textual.widgets import OptionList, Static
from textual.widgets.option_list import Option

from ..config import META_DIR
from ..zoho.calendar import Event, ZohoCalendarProvider
from ..zoho.config import ZohoConfig, is_configured
from ..data import (
    get_due_soon,
    get_inbox_count,
    get_inbox_paths,
    get_stale_projects,
    get_today_focus,
    get_unprocessed_handwritten,
    today_log_exists,
)
from ..tasksource import get_backend
from ..utils import friendly_age, get_file_mtime, get_title, is_review_due


# --------------------------------------------------------------------------- #
# Static cards
# --------------------------------------------------------------------------- #
class DragonCard(Static):
    """Base class for a focusable, read-only dashboard card."""

    DEFAULT_CLASSES = "card"
    can_focus = True
    title: str = "Card"

    def on_mount(self) -> None:
        self.border_title = self.title
        self.refresh_data()

    def refresh_data(self) -> None:
        try:
            self.update(self.build())
        except Exception as exc:  # never let one card crash the dashboard
            self.update(Text(f"⚠ {exc}", style="red"))

    def build(self) -> Text:  # pragma: no cover - overridden
        return Text("")


class CalendarCard(DragonCard):
    """Today's calendar from Zoho. Falls back to a setup hint when unconfigured."""

    title = "📅 Calendar"

    def build(self) -> Text:
        # Synchronous placeholder; the live fetch runs in refresh_data().
        if not is_configured():
            t = Text()
            t.append("Zoho not connected\n\n", style="dim italic")
            t.append("Run: dragon zoho auth", style="cyan")
            return t
        return Text("Loading today…", style="dim")

    def refresh_data(self) -> None:
        super().refresh_data()
        if is_configured():
            self._load()

    @work(exclusive=True, thread=True)
    def _load(self) -> None:
        try:
            cfg = ZohoConfig.load()
            events = ZohoCalendarProvider(cfg).events_for_today()
            content = self._render_events(events)
        except Exception as exc:  # network/auth failures shouldn't crash the card
            content = Text(f"⚠ {exc}", style="red")
        self.app.call_from_thread(self.update, content)

    @staticmethod
    def _render_events(events: list[Event]) -> Text:
        t = Text()
        if not events:
            t.append("Nothing scheduled today ✨", style="dim green")
            return t
        for ev in events:
            t.append(f"{ev.time_label()}  ", style="cyan")
            t.append(f"{ev.title}\n")
            if ev.location:
                t.append(f"      {ev.location}\n", style="dim")
        return t


class FocusCard(DragonCard):
    """Today's single focus, pulled from the daily log. Enter edits it."""

    title = "🎯 Focus"
    BINDINGS = [
        ("enter", "edit_focus", "Set focus"),
        ("l", "log", "Log"),
    ]

    def build(self) -> Text:
        t = Text()
        if not today_log_exists():
            t.append("No daily log yet\n\n", style="dim")
            t.append("Enter → create & edit", style="cyan")
            return t
        focus = get_today_focus()
        if not focus:
            t.append("Focus not set\n\n", style="dim")
            t.append("Enter → set focus", style="cyan")
            return t
        t.append(focus, style="bold green")
        return t

    def action_edit_focus(self) -> None:
        self.app.edit_focus()

    def action_log(self) -> None:
        self.app.log_entry()


class AttentionCard(DragonCard):
    """Reviews due, due-soon projects, unprocessed notes, stale projects."""

    title = "⚠ Attention"

    def build(self) -> Text:
        items: list[tuple[str, str]] = []

        weekly_due, weekly_over = is_review_due(META_DIR, "weekly")
        if weekly_due:
            label = f"Weekly review overdue ({weekly_over}d)" if weekly_over else "Weekly review due"
            items.append((label, "yellow"))

        monthly_due, monthly_over = is_review_due(META_DIR, "monthly")
        if monthly_due:
            label = f"Monthly review overdue ({monthly_over}d)" if monthly_over else "Monthly review due"
            items.append((label, "yellow"))

        for path, due in get_due_soon(days=3):
            items.append((f"Project due {due}: {path.stem[:24]}", "cyan"))

        unprocessed = get_unprocessed_handwritten()
        if unprocessed:
            items.append((f"{unprocessed} unprocessed handwritten notes", "dim"))

        stale = get_stale_projects()
        if len(stale) >= 2:
            items.append((f"{len(stale)} stale projects", "dim"))

        t = Text()
        if not items:
            t.append("Nothing needs attention ✨", style="dim green")
            return t
        for label, style in items:
            t.append("• ", style=style)
            t.append(f"{label}\n", style=style)
        return t


# --------------------------------------------------------------------------- #
# Interactive cards
# --------------------------------------------------------------------------- #
class TasksCard(OptionList):
    """Pending tasks. Space completes the highlighted task; 'a' adds one."""

    DEFAULT_CLASSES = "card"
    title = "✅ Tasks"
    BINDINGS = [
        ("space", "complete", "Complete"),
        ("a", "add", "Add task"),
        ("e", "edit", "Edit"),
    ]
    _by_id: dict[str, tuple[str, str]] = {}

    def on_mount(self) -> None:
        self.refresh_data()

    def refresh_data(self) -> None:
        # Load in a worker so a Zoho network fetch never blocks the UI.
        self._load()

    @work(exclusive=True, thread=True)
    def _load(self) -> None:
        try:
            tm = get_backend()
            data = (
                tm.get_overdue_tasks(),
                tm.get_today_tasks(),
                tm.get_upcoming_tasks(days=3),
                tm.get_pending_tasks(),
            )
        except Exception as exc:  # network/auth issues shouldn't crash the card
            self.app.call_from_thread(self._render_error, str(exc))
            return
        self.app.call_from_thread(self._render_tasks, *data)

    def _render_error(self, msg: str) -> None:
        self.clear_options()
        self.border_title = "✅ Tasks"
        self.add_option(Option(Text(f"⚠ {msg[:38]}", style="red"), disabled=True))

    def _render_tasks(self, overdue, today, upcoming, pending) -> None:
        highlighted = self.highlighted
        self.clear_options()
        self.border_title = f"✅ Tasks ({len(pending)})"
        set_overdue = getattr(self.app, "set_overdue", None)
        if callable(set_overdue):
            set_overdue(len(overdue))

        self._by_id = {}
        if not pending:
            self.add_option(Option(Text("No pending tasks 🎉", style="dim"), disabled=True))
            return

        seen: set[str] = set()

        def add_group(tasks, glyph, style):
            for task in tasks:
                if task.id in seen:
                    continue
                seen.add(task.id)
                self._by_id[task.id] = (task.title, task.due or "")
                label = Text()
                label.append(f"{glyph} ", style=style)
                label.append(task.title[:34])
                if task.due:
                    label.append(f"  {task.due}", style="dim cyan")
                self.add_option(Option(label, id=task.id))

        add_group(overdue, "⚠", "red")
        add_group(today, "●", "yellow")
        add_group(upcoming, "○", "cyan")
        add_group([t for t in pending if t.id not in seen], "□", "white")

        if highlighted is not None and self.option_count:
            self.highlighted = min(highlighted, self.option_count - 1)

    def action_complete(self) -> None:
        if self.highlighted is None:
            return
        option = self.get_option_at_index(self.highlighted)
        if option.id is None:
            return
        self.app.complete_task(option.id)

    def action_add(self) -> None:
        self.app.add_task_flow()

    def action_edit(self) -> None:
        if self.highlighted is None:
            return
        option = self.get_option_at_index(self.highlighted)
        if option.id is None:
            return
        title, due = self._by_id.get(option.id, ("", ""))
        self.app.edit_task_flow(option.id, title, due)


class InboxCard(OptionList):
    """Inbox captures. Enter opens an item in the editor; 'a' captures a new one."""

    DEFAULT_CLASSES = "card"
    title = "📥 Inbox"
    BINDINGS = [("a", "capture", "Capture"), ("p", "process", "Process")]

    def on_mount(self) -> None:
        self.refresh_data()

    def refresh_data(self) -> None:
        highlighted = self.highlighted
        self.clear_options()
        count = get_inbox_count()
        self.border_title = f"📥 Inbox ({count})"

        if count == 0:
            self.add_option(Option(Text("Empty — all clear", style="dim"), disabled=True))
            return

        for path in get_inbox_paths():
            label = Text()
            label.append(f"{get_title(path)[:32]}  ")
            label.append(friendly_age(get_file_mtime(path)), style="dim")
            self.add_option(Option(label, id=str(path)))

        if highlighted is not None and self.option_count:
            self.highlighted = min(highlighted, self.option_count - 1)

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        if event.option.id:
            self.app.open_path(Path(event.option.id))

    def action_capture(self) -> None:
        self.app.capture()

    def action_process(self) -> None:
        if self.highlighted is None:
            return
        option = self.get_option_at_index(self.highlighted)
        if option and option.id:
            self.app.process_inbox_item(Path(option.id))
