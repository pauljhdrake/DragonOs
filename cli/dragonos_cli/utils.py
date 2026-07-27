"""Utility functions for DragonOS CLI."""

import os
import re
import subprocess
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional

import yaml


def today_str() -> str:
    """Return today's date as YYYY-MM-DD."""
    return date.today().isoformat()


def iso_week_str(d: Optional[date] = None) -> str:
    """Return the ISO week as YYYY-Www (e.g. 2026-W30)."""
    d = d or date.today()
    year, week, _ = d.isocalendar()
    return f"{year}-W{week:02d}"


def month_str(d: Optional[date] = None) -> str:
    """Return the calendar month as YYYY-MM."""
    d = d or date.today()
    return d.strftime("%Y-%m")


def parse_date(date_str: str) -> Optional[date]:
    """Parse a YYYY-MM-DD string to a date object."""
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


def days_ago(d: date) -> int:
    """Return how many days ago a date was."""
    return (date.today() - d).days


def friendly_age(d: date) -> str:
    """Return a human-friendly age string."""
    days = days_ago(d)
    if days == 0:
        return "today"
    elif days == 1:
        return "yesterday"
    elif days < 7:
        return f"{days} days ago"
    elif days < 30:
        weeks = days // 7
        return f"{weeks} week{'s' if weeks > 1 else ''} ago"
    else:
        months = days // 30
        return f"{months} month{'s' if months > 1 else ''} ago"


def get_file_mtime(path: Path) -> date:
    """Get the modification date of a file."""
    timestamp = path.stat().st_mtime
    return datetime.fromtimestamp(timestamp).date()


def read_frontmatter(path: Path) -> dict:
    """Read YAML frontmatter from a markdown file."""
    content = path.read_text()

    if not content.startswith("---"):
        return {}

    # Find the closing ---
    end_match = re.search(r"\n---\s*\n", content[3:])
    if not end_match:
        return {}

    yaml_content = content[3 : end_match.start() + 3]

    try:
        return yaml.safe_load(yaml_content) or {}
    except yaml.YAMLError:
        return {}


def read_body(path: Path) -> str:
    """Read the body of a markdown file (excluding frontmatter)."""
    content = path.read_text()

    if not content.startswith("---"):
        return content

    # Find the closing ---
    end_match = re.search(r"\n---\s*\n", content[3:])
    if not end_match:
        return content

    return content[end_match.end() + 3 :].strip()


def open_in_editor(path: Path, editor: str) -> None:
    """Open a file in the specified editor."""
    subprocess.run([editor, str(path)])


def get_first_heading(path: Path) -> Optional[str]:
    """Get the first H1 heading from a markdown file."""
    content = path.read_text()

    for line in content.split("\n"):
        if line.startswith("# "):
            return line[2:].strip()

    return None


def get_title(path: Path) -> str:
    """Get a display title for a file (heading or filename)."""
    heading = get_first_heading(path)
    if heading:
        return heading
    return path.stem


def load_reviews_meta(meta_dir: Path) -> dict:
    """Load the reviews.yaml tracking file."""
    reviews_file = meta_dir / "reviews.yaml"
    if not reviews_file.exists():
        return {
            "weekly": {"last": None, "interval_days": 7},
            "monthly": {"last": None, "interval_days": 30},
        }

    try:
        return yaml.safe_load(reviews_file.read_text()) or {}
    except yaml.YAMLError:
        return {}


def save_reviews_meta(meta_dir: Path, data: dict) -> None:
    """Save the reviews.yaml tracking file."""
    reviews_file = meta_dir / "reviews.yaml"
    content = "# Review tracking - updated automatically by dragon CLI\n"
    content += yaml.dump(data, default_flow_style=False)
    reviews_file.write_text(content)


def is_review_due(meta_dir: Path, review_type: str) -> tuple[bool, Optional[int]]:
    """Check if a review is due. Returns (is_due, days_overdue)."""
    reviews = load_reviews_meta(meta_dir)

    review_data = reviews.get(review_type, {})
    last = review_data.get("last")
    interval = review_data.get("interval_days", 7 if review_type == "weekly" else 30)

    if last is None:
        return True, None

    last_date = parse_date(last)
    if last_date is None:
        return True, None

    days_since = days_ago(last_date)
    if days_since >= interval:
        return True, days_since - interval

    return False, None
