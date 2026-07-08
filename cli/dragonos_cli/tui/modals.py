"""Small modal prompts for the dashboard (capture, add task)."""

from __future__ import annotations

from textual import on
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, Label


class CapturePrompt(ModalScreen[str | None]):
    """One-line prompt. Dismisses with the entered text, or None on escape."""

    BINDINGS = [("escape", "cancel", "Cancel")]

    def __init__(self, title: str = "Capture", placeholder: str = "") -> None:
        super().__init__()
        self._title = title
        self._placeholder = placeholder

    def compose(self) -> ComposeResult:
        with Vertical(id="prompt-box"):
            yield Label(self._title, id="prompt-title")
            yield Input(placeholder=self._placeholder, id="prompt-input")

    def on_mount(self) -> None:
        self.query_one(Input).focus()

    @on(Input.Submitted)
    def _submit(self, event: Input.Submitted) -> None:
        value = event.value.strip()
        self.dismiss(value or None)

    def action_cancel(self) -> None:
        self.dismiss(None)


class TaskPrompt(ModalScreen[tuple[str, str] | None]):
    """Prompt for a task title and an optional due date.

    Returns (title, due_input) or None. Tab/Enter move between fields;
    Enter on the due field (or an empty title-then-Enter twice) submits.
    """

    BINDINGS = [("escape", "cancel", "Cancel")]

    def __init__(self, title: str = "", due: str = "", heading: str = "New task") -> None:
        super().__init__()
        self._title = title
        self._due = due
        self._heading = heading

    def compose(self) -> ComposeResult:
        with Vertical(id="prompt-box"):
            yield Label(self._heading, id="prompt-title")
            yield Input(value=self._title, placeholder="Task title", id="task-title")
            yield Input(
                value=self._due,
                placeholder="Due? (blank, 'tomorrow', 'in 3 days', YYYY-MM-DD)",
                id="task-due",
            )
            yield Label("Enter to save · Esc to cancel", id="prompt-hint")

    def on_mount(self) -> None:
        self.query_one("#task-title", Input).focus()

    @on(Input.Submitted, "#task-title")
    def _title_submitted(self) -> None:
        self.query_one("#task-due", Input).focus()

    @on(Input.Submitted, "#task-due")
    def _due_submitted(self) -> None:
        self._finish()

    def _finish(self) -> None:
        title = self.query_one("#task-title", Input).value.strip()
        due = self.query_one("#task-due", Input).value.strip()
        self.dismiss((title, due) if title else None)

    def action_cancel(self) -> None:
        self.dismiss(None)
