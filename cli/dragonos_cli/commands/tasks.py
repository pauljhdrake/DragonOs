"""Task management commands."""

import click

from ..config import DRAGONOS_HOME, ensure_structure
from ..tasks import parse_friendly_date
from ..tasksource import backend_name, get_backend


@click.command("task")
@click.argument("action", type=click.Choice(["add", "list", "done", "delete"]))
@click.argument("args", nargs=-1)
def task(action: str, args: tuple[str, ...]):
    """Manage tasks.

    Examples:
        dragon task add "Write weekly update"
        dragon task add "Review PRs" --due tomorrow
        dragon task list
        dragon task done abc123
        dragon task delete abc123
    """
    ensure_structure(DRAGONOS_HOME)
    tm = get_backend()

    if action == "add":
        _add_task(tm, args)
    elif action == "list":
        _list_tasks(tm, args)
    elif action == "done":
        _complete_task(tm, args)
    elif action == "delete":
        _delete_task(tm, args)


def _add_task(tm, args: tuple[str, ...]):
    """Add a new task."""
    if not args:
        click.echo("Error: task title required")
        return

    title = " ".join(args)

    # Ask for optional due date
    click.echo()
    due_input = click.prompt(
        "Due date? (YYYY-MM-DD, 'tomorrow', 'next week', or leave empty)",
        default="",
        show_default=False,
    )

    due = None
    if due_input:
        due = parse_friendly_date(due_input)
        if not due:
            click.secho(
                f"Warning: couldn't parse '{due_input}', saving without due date",
                fg="yellow",
            )

    task = tm.add_task(title=title, due=due)

    click.secho(f"✓ Added task: {task.title}", fg="green")
    if task.due:
        click.echo(f"  Due: {task.due}")
    click.echo(f"  ID: {task.id}")


def _list_tasks(tm, args: tuple[str, ...]):
    """List pending tasks, bucketed."""
    overdue = tm.get_overdue_tasks()
    today = tm.get_today_tasks()
    upcoming = tm.get_upcoming_tasks(days=3650)
    pending = tm.get_pending_tasks()
    scheduled = {t.id for t in overdue + today + upcoming}
    no_due = [t for t in pending if not t.due and t.id not in scheduled]

    click.secho(f"Pending tasks ({backend_name()}):", bold=True)
    if not pending:
        click.echo("No tasks")
        return
    click.echo()

    if overdue:
        click.secho("⚠️  OVERDUE:", fg="red", bold=True)
        for t in sorted(overdue, key=lambda x: x.due or ""):
            click.echo(f"  [ ] {t.title}")
            click.secho(f"      Due: {t.due} | ID: {t.id}", fg="red", dim=True)

    if today:
        click.secho("📅 TODAY:", fg="yellow", bold=True)
        for t in today:
            click.echo(f"  [ ] {t.title}")
            click.secho(f"      ID: {t.id}", dim=True)

    if upcoming:
        click.secho("📆 UPCOMING:", bold=True)
        for t in upcoming:
            click.echo(f"  [ ] {t.title}")
            click.secho(f"      Due: {t.due} | ID: {t.id}", dim=True)

    if no_due:
        click.secho("📋 NO DUE DATE:", dim=True)
        for t in no_due:
            click.echo(f"  [ ] {t.title}")
            click.secho(f"      ID: {t.id}", dim=True)


def _complete_task(tm, args: tuple[str, ...]):
    """Mark a task as complete."""
    if not args:
        click.echo("Error: task ID required")
        click.echo("Usage: dragon task done <task_id>")
        return

    task_id = args[0]
    task = tm.get_task(task_id)

    if not task:
        click.secho(f"Error: task '{task_id}' not found", fg="red")
        return

    tm.complete_task(task_id)
    click.secho(f"✓ Completed: {task.title}", fg="green")


def _delete_task(tm, args: tuple[str, ...]):
    """Delete a task."""
    if not args:
        click.echo("Error: task ID required")
        click.echo("Usage: dragon task delete <task_id>")
        return

    task_id = args[0]
    task = tm.get_task(task_id)

    if not task:
        click.secho(f"Error: task '{task_id}' not found", fg="red")
        return

    if click.confirm(f"Delete task: {task.title}?"):
        tm.delete_task(task_id)
        click.secho("Task deleted", fg="green")
