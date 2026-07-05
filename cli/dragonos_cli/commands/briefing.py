"""Briefing command - the default view when running `dragon`."""

import random

import click

from ..config import (
    DAILY_DIR,
    DRAGON_ART,
    DRAGON_EMOJI,
    DRAGONOS_HOME,
    META_DIR,
    ensure_structure,
    get_dragon_display,
)
from ..data import (
    get_inbox_count,
    get_stale_projects,
    get_today_focus,
    get_unprocessed_handwritten,
    get_yesterday_wins,
)
from ..tasks import TaskManager
from ..utils import (
    is_review_due,
    today_str,
)

# Encouraging prompts
ENCOURAGEMENTS = [
    "💡 Small steps compound. Just set one focus today.",
    "🌱 Progress over perfection. What's one thing that matters?",
    "⚡ You don't need to do it all today. Pick one focus.",
    "🎯 Clarity beats volume. What's the one thing?",
    "🔥 Energy follows action. Start with today's focus.",
    "🌊 Ride the momentum. What's today's priority?",
    "✨ Show up, even imperfectly. Set today's intention.",
    "🎪 Life is chaos. DragonOS has your back. Pick a focus.",
]


@click.command("briefing")
def briefing():
    """Show the daily briefing."""
    ensure_structure(DRAGONOS_HOME)

    # Header with dragon
    dragon_display = get_dragon_display()

    click.echo()

    if dragon_display == "ascii":
        click.secho(DRAGON_ART, fg="cyan", bold=True)
        click.secho("━" * 50, fg="cyan")
        click.secho(
            f"         DragonOS - {today_str()}".center(50), fg="cyan", bold=True
        )
        click.secho("━" * 50, fg="cyan")
    elif dragon_display == "emoji":
        click.secho("━" * 50, fg="cyan")
        click.secho(
            f"      {DRAGON_EMOJI}  DragonOS - {today_str()}  {DRAGON_EMOJI}".center(
                50
            ),
            fg="cyan",
            bold=True,
        )
        click.secho("━" * 50, fg="cyan")
    else:  # none
        click.secho("━" * 50, fg="cyan")
        click.secho(
            f"         DragonOS - {today_str()}".center(50), fg="cyan", bold=True
        )
        click.secho("━" * 50, fg="cyan")

    click.echo()

    # Encouraging prompt
    click.secho(random.choice(ENCOURAGEMENTS), fg="bright_blue")
    click.echo()

    # Check for overdue reviews
    weekly_due, weekly_overdue = is_review_due(META_DIR, "weekly")
    monthly_due, monthly_overdue = is_review_due(META_DIR, "monthly")

    attention_needed = []

    if weekly_due:
        if weekly_overdue:
            attention_needed.append(f"Weekly review overdue ({weekly_overdue} days)")
        else:
            attention_needed.append("Weekly review due")

    if monthly_due:
        if monthly_overdue:
            attention_needed.append(f"Monthly review overdue ({monthly_overdue} days)")
        else:
            attention_needed.append("Monthly review due")

    # Today's focus
    focus = get_today_focus()
    today_file = DAILY_DIR / f"{today_str()}.md"

    if not today_file.exists():
        click.secho("📝 NEXT STEP:", bold=True, fg="yellow")
        click.echo("   Create today's daily log")
        click.secho("   Run: dragon new", fg="bright_blue")
        click.echo()
    elif not focus:
        click.secho("🎯 NEXT STEP:", bold=True, fg="yellow")
        click.echo("   Set today's focus")
        click.secho("   Run: dragon today", fg="bright_blue")
        click.echo()
    else:
        click.secho("🎯 TODAY'S FOCUS:", bold=True, fg="green")
        click.echo(f"   {focus}")
        click.echo()

    # Tasks
    tm = TaskManager(META_DIR)
    overdue = tm.get_overdue_tasks()
    today_tasks = tm.get_today_tasks()
    upcoming = tm.get_upcoming_tasks(days=3)
    all_pending = tm.get_pending_tasks()

    if overdue or today_tasks or all_pending:
        click.secho("📋 TASKS:", bold=True)

        if overdue:
            click.secho("   ⚠️  OVERDUE:", fg="red")
            for task in overdue[:3]:
                click.echo(f"      [ ] {task.title[:50]}")
                click.secho(f"          Due: {task.due} | ID: {task.id}", dim=True)

        if today_tasks:
            click.secho("   📅 TODAY:", fg="yellow")
            for task in today_tasks[:5]:
                click.echo(f"      [ ] {task.title[:50]}")
                click.secho(f"          ID: {task.id}", dim=True)

        # Show other pending tasks (no due date)
        no_due = [t for t in all_pending if not t.due and not t.is_overdue()]
        if no_due and not today_tasks and not overdue:
            click.secho("   📝 PENDING:", dim=True)
            for task in no_due[:5]:
                click.echo(f"      [ ] {task.title[:50]}")
                click.secho(f"          ID: {task.id}", dim=True)

        if upcoming:
            click.secho("   📆 UPCOMING:", dim=True)
            for task in upcoming[:3]:
                click.echo(f"      [ ] {task.title[:50]}")
                click.secho(f"          Due: {task.due} | ID: {task.id}", dim=True)

        click.echo()
        click.secho("   To manage tasks: dragon task list", dim=True)
        click.echo()

    # Inbox
    inbox_count = get_inbox_count()
    if inbox_count > 0:
        click.secho("📥 INBOX:", bold=True, fg="yellow")
        click.echo(f"   {inbox_count} item{'s' if inbox_count != 1 else ''} waiting")
        click.secho("   Run: dragon process", fg="bright_blue")
        click.echo()
        if inbox_count not in attention_needed:
            attention_needed.append(f"{inbox_count} inbox items")

    # Yesterday's wins
    wins = get_yesterday_wins()
    if wins:
        click.secho("🎉 YESTERDAY'S WINS:", bold=True, fg="green")
        for win in wins:
            click.echo(f"   ✓ {win}")
        click.echo()

    # Unprocessed handwritten
    unprocessed = get_unprocessed_handwritten()
    if unprocessed > 0:
        attention_needed.append(f"{unprocessed} unprocessed handwritten notes")

    # Stale projects
    stale = get_stale_projects()
    if stale and len(stale) >= 2:
        attention_needed.append(f"{len(stale)} stale projects")

    # Attention needed summary
    if attention_needed:
        click.secho("⚠️  ATTENTION NEEDED:", bold=True, fg="yellow")
        for item in attention_needed:
            click.echo(f"   • {item}")
        click.echo()

    # Footer
    click.secho("─" * 50, dim=True)
    click.secho("Commands: dragon new | dragon task add | dragon process", dim=True)
    click.secho("          dragon task list | dragon review weekly", dim=True)
    click.echo()
