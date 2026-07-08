"""Task management for DragonOS."""

from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional
from uuid import uuid4

import yaml

from .utils import parse_date, today_str


class Task:
    """Represents a single task."""

    def __init__(
        self,
        title: str,
        task_id: Optional[str] = None,
        status: str = "pending",
        due: Optional[str] = None,
        project: Optional[str] = None,
        created: Optional[str] = None,
        completed: Optional[str] = None,
    ):
        self.id = task_id or str(uuid4())[:8]
        self.title = title
        self.status = status  # pending, completed, cancelled
        self.due = due  # YYYY-MM-DD or None
        self.project = project  # project filename or None
        self.created = created or today_str()
        self.completed = completed

    def to_dict(self) -> dict:
        """Convert to dictionary for YAML storage."""
        return {
            "id": self.id,
            "title": self.title,
            "status": self.status,
            "due": self.due,
            "project": self.project,
            "created": self.created,
            "completed": self.completed,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        """Create Task from dictionary."""
        return cls(
            task_id=data.get("id"),
            title=data["title"],
            status=data.get("status", "pending"),
            due=data.get("due"),
            project=data.get("project"),
            created=data.get("created"),
            completed=data.get("completed"),
        )

    def is_due_soon(self, days: int = 3) -> bool:
        """Check if task is due within N days."""
        if not self.due:
            return False
        due_date = parse_date(self.due)
        if not due_date:
            return False
        days_until = (due_date - date.today()).days
        return 0 <= days_until <= days

    def is_overdue(self) -> bool:
        """Check if task is overdue."""
        if not self.due:
            return False
        due_date = parse_date(self.due)
        if not due_date:
            return False
        return due_date < date.today()


class TaskManager:
    """Manages tasks stored in .meta/tasks.yaml."""

    def __init__(self, meta_dir: Path):
        self.meta_dir = meta_dir
        self.tasks_file = meta_dir / "tasks.yaml"

    def load_tasks(self) -> list[Task]:
        """Load all tasks from tasks.yaml."""
        if not self.tasks_file.exists():
            return []

        try:
            data = yaml.safe_load(self.tasks_file.read_text())
            if not data or "tasks" not in data:
                return []
            return [Task.from_dict(t) for t in data["tasks"]]
        except yaml.YAMLError:
            return []

    def save_tasks(self, tasks: list[Task]) -> None:
        """Save tasks to tasks.yaml."""
        self.meta_dir.mkdir(parents=True, exist_ok=True)

        content = "# Tasks - managed by dragon CLI\n"
        content += yaml.dump(
            {"tasks": [t.to_dict() for t in tasks]}, default_flow_style=False
        )
        self.tasks_file.write_text(content)

    def add_task(
        self,
        title: str,
        due: Optional[str] = None,
        project: Optional[str] = None,
    ) -> Task:
        """Add a new task."""
        tasks = self.load_tasks()
        task = Task(title=title, due=due, project=project)
        tasks.append(task)
        self.save_tasks(tasks)
        return task

    def get_task(self, task_id: str) -> Optional[Task]:
        """Get a task by ID."""
        tasks = self.load_tasks()
        for task in tasks:
            if task.id == task_id:
                return task
        return None

    def update_task(self, task: Task) -> None:
        """Update an existing task."""
        tasks = self.load_tasks()
        for i, t in enumerate(tasks):
            if t.id == task.id:
                tasks[i] = task
                break
        self.save_tasks(tasks)

    def edit_task(
        self, task_id: str, title: Optional[str] = None, due: Optional[str] = None
    ) -> bool:
        """Update a task's title and/or due date."""
        task = self.get_task(task_id)
        if not task:
            return False
        if title:
            task.title = title
        if due:
            task.due = due
        self.update_task(task)
        return True

    def complete_task(self, task_id: str) -> bool:
        """Mark a task as completed."""
        task = self.get_task(task_id)
        if not task:
            return False
        task.status = "completed"
        task.completed = today_str()
        self.update_task(task)
        return True

    def delete_task(self, task_id: str) -> bool:
        """Delete a task."""
        tasks = self.load_tasks()
        original_len = len(tasks)
        tasks = [t for t in tasks if t.id != task_id]
        if len(tasks) < original_len:
            self.save_tasks(tasks)
            return True
        return False

    def get_pending_tasks(self) -> list[Task]:
        """Get all pending tasks."""
        return [t for t in self.load_tasks() if t.status == "pending"]

    def get_today_tasks(self) -> list[Task]:
        """Get tasks due today."""
        today = today_str()
        return [t for t in self.get_pending_tasks() if t.due == today]

    def get_overdue_tasks(self) -> list[Task]:
        """Get overdue tasks."""
        return [t for t in self.get_pending_tasks() if t.is_overdue()]

    def get_upcoming_tasks(self, days: int = 7) -> list[Task]:
        """Get tasks due in the next N days."""
        pending = self.get_pending_tasks()
        upcoming = []
        for task in pending:
            if task.due:
                due_date = parse_date(task.due)
                if due_date:
                    days_until = (due_date - date.today()).days
                    if 0 < days_until <= days:
                        upcoming.append(task)
        return sorted(upcoming, key=lambda t: t.due or "9999-12-31")


def parse_friendly_date(date_str: str) -> Optional[str]:
    """Parse friendly date strings like 'tomorrow', 'next week' to YYYY-MM-DD."""
    date_str = date_str.lower().strip()

    if date_str in ("today", ""):
        return today_str()

    if date_str == "tomorrow":
        return (date.today() + timedelta(days=1)).isoformat()

    if date_str == "next week":
        return (date.today() + timedelta(days=7)).isoformat()

    if date_str.startswith("in "):
        # "in 3 days", "in 2 weeks"
        parts = date_str[3:].split()
        if len(parts) == 2:
            try:
                num = int(parts[0])
                unit = parts[1].lower()
                if unit in ("day", "days"):
                    return (date.today() + timedelta(days=num)).isoformat()
                elif unit in ("week", "weeks"):
                    return (date.today() + timedelta(weeks=num)).isoformat()
            except ValueError:
                pass

    # Try parsing as YYYY-MM-DD
    try:
        parsed = datetime.strptime(date_str, "%Y-%m-%d").date()
        return parsed.isoformat()
    except ValueError:
        return None
