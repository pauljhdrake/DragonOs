"""The DragonOS terminal dashboard application.

A composable grid of widget cards (Glint-inspired) reading from the local
DragonOS filesystem. Navigation cycles cards with Tab; each card exposes its
own keys when focused (Phase B): Tasks — space complete / a add; Inbox — enter
open / a capture; Focus — enter edit. ``r`` refreshes, ``q`` quits.
"""

from __future__ import annotations

from pathlib import Path

from textual.app import App, ComposeResult
from textual.containers import Grid
from textual.reactive import reactive
from textual.widgets import Footer, Header, Static, TabbedContent, TabPane

from .. import actions
from ..config import DRAGONOS_HOME, META_DIR, ensure_structure, get_editor
from ..data import get_inbox_count
from ..tasksource import get_backend
from ..utils import open_in_editor, today_str
from .briefing_view import BriefingView
from .modals import CapturePrompt, TaskPrompt
from .widgets import (
    AttentionCard,
    CalendarCard,
    FocusCard,
    InboxCard,
    TasksCard,
)


class StatusBar(Static):
    """Bottom status line: date · inbox count · overdue count."""

    inbox = reactive(0)
    overdue = reactive(0)

    def render(self) -> str:
        return (
            f" 🐉 {today_str()}"
            f"   📥 {self.inbox} inbox"
            f"   ⏰ {self.overdue} overdue"
        )


class DragonApp(App):
    """DragonOS dashboard."""

    TITLE = "DragonOS"
    SUB_TITLE = "dashboard"

    CSS = """
    Grid#dashboard {
        grid-size: 2 3;
        grid-gutter: 1;
        grid-rows: 1fr 1fr 1fr;
        padding: 1;
    }
    .card {
        border: round $primary;
        padding: 0 1;
        height: 100%;
    }
    .card:focus {
        border: round $accent;
        background: $boost;
    }
    #attention {
        column-span: 2;
    }
    BriefingView {
        padding: 1 2;
    }
    StatusBar {
        dock: bottom;
        height: 1;
        background: $panel;
        color: $text-muted;
    }
    CapturePrompt, TaskPrompt {
        align: center middle;
    }
    #prompt-box {
        width: 64;
        height: auto;
        padding: 1 2;
        background: $surface;
        border: thick $accent;
    }
    #prompt-title {
        text-style: bold;
        margin-bottom: 1;
    }
    #prompt-hint {
        color: $text-muted;
        margin-top: 1;
    }
    """

    BINDINGS = [
        ("g", "generate", "Brief"),
        ("b", "show_briefing", "Briefing"),
        ("d", "show_dashboard", "Dashboard"),
        ("r", "refresh", "Refresh"),
        ("q", "quit", "Quit"),
    ]

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with TabbedContent(initial="tab-briefing"):
            with TabPane("Briefing", id="tab-briefing"):
                yield BriefingView(id="briefing")
            with TabPane("Dashboard", id="tab-dashboard"):
                with Grid(id="dashboard"):
                    yield CalendarCard()
                    yield TasksCard()
                    yield FocusCard()
                    yield InboxCard()
                    yield AttentionCard(id="attention")
        yield StatusBar()
        yield Footer()

    def on_mount(self) -> None:
        ensure_structure(DRAGONOS_HOME)
        self._update_status()

    # -- shared refresh ---------------------------------------------------- #
    def _update_status(self) -> None:
        # inbox is a fast local read; overdue is set by the Tasks card's worker
        # (avoids a blocking Zoho fetch here).
        self.query_one(StatusBar).inbox = get_inbox_count()

    def set_overdue(self, count: int) -> None:
        self.query_one(StatusBar).overdue = count

    def refresh_all(self) -> None:
        for card in self.query(".card"):
            refresh = getattr(card, "refresh_data", None)
            if callable(refresh):
                refresh()
        self.query_one(BriefingView).load()
        self._update_status()

    def action_refresh(self) -> None:
        self.refresh_all()
        self.notify("Refreshed", timeout=1)

    # -- briefing / navigation --------------------------------------------- #
    def action_generate(self) -> None:
        self.query_one(TabbedContent).active = "tab-briefing"
        self.query_one(BriefingView).generate()
        self.notify("Synthesising briefing…", timeout=2)

    def action_show_briefing(self) -> None:
        self.query_one(TabbedContent).active = "tab-briefing"

    def action_show_dashboard(self) -> None:
        self.query_one(TabbedContent).active = "tab-dashboard"

    # -- card actions ------------------------------------------------------ #
    def complete_task(self, task_id: str) -> None:
        backend = get_backend()
        task = backend.get_task(task_id)
        backend.complete_task(task_id)
        self.refresh_all()
        title = task.title if task else "task"
        self.notify(f"Completed ✓ {title[:30]}", timeout=1)

    def add_task_flow(self) -> None:
        def done(result: tuple[str, str] | None) -> None:
            if not result:
                return
            title, due = result
            task = actions.add_task(title, due)
            self.refresh_all()
            suffix = f" (due {task.due})" if task.due else ""
            self.notify(f"Added task: {title[:30]}{suffix}", timeout=2)

        self.push_screen(TaskPrompt(), done)

    def edit_task_flow(self, task_id: str, current_title: str, current_due: str) -> None:
        def done(result: tuple[str, str] | None) -> None:
            if not result:
                return
            title, due = result
            actions.edit_task(task_id, title, due)
            self.refresh_all()
            self.notify(f"Updated: {title[:30]}", timeout=2)

        self.push_screen(
            TaskPrompt(title=current_title, due=current_due, heading="Edit task"), done
        )

    def capture(self) -> None:
        def done(text: str | None) -> None:
            if not text:
                return
            actions.capture_to_inbox(text)
            self.refresh_all()
            self.notify(f"Captured: {text[:30]}", timeout=2)

        self.push_screen(CapturePrompt("Capture to inbox", "What's on your mind?"), done)

    def edit_focus(self) -> None:
        self.open_path(actions.ensure_today_log())

    def open_path(self, path: Path) -> None:
        editor = get_editor()
        with self.suspend():
            open_in_editor(path, editor)
        self.refresh_all()


def run() -> None:
    """Launch the dashboard."""
    DragonApp().run()
