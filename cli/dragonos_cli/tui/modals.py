"""Small modal prompts for the dashboard (capture, add task)."""

from __future__ import annotations

from pathlib import Path

from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, Label, OptionList, Static
from textual.widgets.option_list import Option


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


class InboxProcessMenu(ModalScreen[str | None]):
    """Triage menu for one inbox item. Dismisses with a disposition code
    ('task' | 'project' | 'knowledge' | 'existing' | 'archive' | 'delete'), or
    None to skip."""

    BINDINGS = [
        Binding("1", "choose('task')", "Task"),
        Binding("2", "choose('project')", "New project"),
        Binding("3", "choose('knowledge')", "Knowledge"),
        Binding("4", "choose('existing')", "Existing project"),
        Binding("5", "choose('archive')", "Archive"),
        Binding("6", "choose('delete')", "Delete"),
        Binding("escape", "cancel", "Skip"),
    ]

    def __init__(self, title: str, preview: str = "") -> None:
        super().__init__()
        self._title = title
        self._preview = preview

    def compose(self) -> ComposeResult:
        with Vertical(id="prompt-box"):
            yield Label(f"Process: {self._title}", id="prompt-title")
            if self._preview:
                yield Static(self._preview, id="process-preview")
            yield Label(
                "[1] Task   [2] New project   [3] Knowledge\n"
                "[4] Existing project   [5] Archive   [6] Delete\n"
                "Esc to skip",
                id="prompt-hint",
            )

    def action_choose(self, code: str) -> None:
        self.dismiss(code)

    def action_cancel(self) -> None:
        self.dismiss(None)


class ProjectPicker(ModalScreen["Path | None"]):
    """Pick an existing project. Dismisses with its path, or None."""

    BINDINGS = [("escape", "cancel", "Cancel")]

    def __init__(self, projects: list[Path], titles: list[str]) -> None:
        super().__init__()
        self._projects = projects
        self._titles = titles

    def compose(self) -> ComposeResult:
        with Vertical(id="prompt-box"):
            yield Label("Add to which project?", id="prompt-title")
            yield OptionList(
                *(Option(t, id=str(p)) for p, t in zip(self._projects, self._titles))
            )

    def on_mount(self) -> None:
        self.query_one(OptionList).focus()

    @on(OptionList.OptionSelected)
    def _selected(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(Path(event.option.id) if event.option.id else None)

    def action_cancel(self) -> None:
        self.dismiss(None)


class ConfirmModal(ModalScreen[bool]):
    """Yes/no confirmation. Dismisses True on 'y', False otherwise."""

    BINDINGS = [
        ("y", "yes", "Yes"),
        ("n", "cancel", "No"),
        ("escape", "cancel", "No"),
    ]

    def __init__(self, question: str) -> None:
        super().__init__()
        self._question = question

    def compose(self) -> ComposeResult:
        with Vertical(id="prompt-box"):
            yield Label(self._question, id="prompt-title")
            yield Label("y / n", id="prompt-hint")

    def action_yes(self) -> None:
        self.dismiss(True)

    def action_cancel(self) -> None:
        self.dismiss(False)
