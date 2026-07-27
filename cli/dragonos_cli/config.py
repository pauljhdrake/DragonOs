"""Configuration management for DragonOS CLI."""

import os
import shutil
from pathlib import Path

# ASCII Dragon Art
DRAGON_ART = """
    /\\_/\\
   ( o.o )
    > ^ <    ~RAWR~
   /|   |\\
  (_|   |_)
"""

DRAGON_EMOJI = "🐉"


def get_dragonos_home() -> Path:
    """Get the DragonOS data directory.

    Priority:
    1. DRAGONOS_HOME environment variable
    2. ~/.local/share/dragonos/ (XDG default)
    """
    env_home = os.environ.get("DRAGONOS_HOME")
    if env_home:
        return Path(env_home).expanduser()

    return Path.home() / ".local" / "share" / "dragonos"


def get_dragon_display() -> str:
    """Get dragon display preference.

    Returns 'emoji', 'ascii', or 'none' based on DRAGONOS_DRAGON env var.
    Defaults to 'emoji'.
    """
    dragon_pref = os.environ.get("DRAGONOS_DRAGON", "emoji").lower()
    if dragon_pref in ("ascii", "art"):
        return "ascii"
    elif dragon_pref in ("none", "off", "no"):
        return "none"
    else:
        return "emoji"


def get_editor() -> str:
    """Get the preferred editor.

    Priority:
    1. $EDITOR environment variable
    2. zed (if available)
    3. nvim (if available)
    4. micro
    """
    # Check EDITOR env var
    editor = os.environ.get("EDITOR")
    if editor:
        return editor

    # Check for available editors in order of preference
    for candidate in ["zed", "nvim", "micro"]:
        if shutil.which(candidate):
            return candidate

    # Fallback
    return "micro"


def ensure_structure(base: Path) -> None:
    """Ensure the DragonOS folder structure exists."""
    directories = [
        "00_inbox",
        "10_daily",
        "20_projects",
        "30_knowledge",
        "40_governance",
        "90_handwritten_raw",
        "99_archive",
        ".meta",
    ]

    for d in directories:
        (base / d).mkdir(parents=True, exist_ok=True)

    # Ensure reviews.yaml exists
    reviews_file = base / ".meta" / "reviews.yaml"
    if not reviews_file.exists():
        reviews_file.write_text(
            "# Review tracking - updated automatically by dragon CLI\n"
            "weekly:\n"
            "  last: null\n"
            "  interval_days: 7\n"
            "monthly:\n"
            "  last: null\n"
            "  interval_days: 30\n"
        )


# Commonly used paths
DRAGONOS_HOME = get_dragonos_home()
INBOX_DIR = DRAGONOS_HOME / "00_inbox"
DAILY_DIR = DRAGONOS_HOME / "10_daily"
WEEKLY_DIR = DAILY_DIR / "weekly"
MONTHLY_DIR = DAILY_DIR / "monthly"
PROJECTS_DIR = DRAGONOS_HOME / "20_projects"
KNOWLEDGE_DIR = DRAGONOS_HOME / "30_knowledge"
GOVERNANCE_DIR = DRAGONOS_HOME / "40_governance"
HANDWRITTEN_DIR = DRAGONOS_HOME / "90_handwritten_raw"
ARCHIVE_DIR = DRAGONOS_HOME / "99_archive"
META_DIR = DRAGONOS_HOME / ".meta"
