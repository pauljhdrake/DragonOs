# DragonOS CLI

Command-line interface for DragonOS.

## Installation

```bash
cd cli
pip install -e .
```

This installs the `dragon` command.

## Configuration

### Data Directory

By default, DragonOS stores data in `~/.local/share/dragonos/`.

Override with the `DRAGONOS_HOME` environment variable:

```bash
export DRAGONOS_HOME=~/my-dragonos
```

### Editor

The CLI uses editors in this order:
1. `$EDITOR` environment variable
2. `zed` (if available)
3. `nvim` (if available)
4. `micro`

### Dragon Display

Control the dragon shown in the briefing:

```bash
export DRAGONOS_DRAGON=emoji  # Default: 🐉
export DRAGONOS_DRAGON=ascii  # ASCII art dragon
export DRAGONOS_DRAGON=none   # No dragon (minimal)
```

## Commands

### Daily Briefing

```bash
dragon              # Show briefing (focus, inbox count, stale projects, due dates)
```

### Daily Log

```bash
dragon new          # Create today's daily log and open in editor
dragon new --no-edit  # Create without opening
dragon today        # Open today's log (creates if needed)
dragon today --print  # Just print the path
```

### Capture

```bash
dragon add This is a quick thought   # Add to inbox
dragon add "Remember to call Bob"    # Quotes work too
```

### Review

```bash
dragon inbox        # List inbox items
dragon inbox --open # Open inbox directory in editor
dragon projects     # List active projects
dragon projects --all  # Include paused projects
dragon stale        # List items not touched in 7+ days
dragon stale --days 14  # Custom threshold
dragon unprocessed  # List unprocessed handwritten notes
```

### Weekly/Monthly Reviews

```bash
dragon review weekly   # Interactive weekly review
dragon review monthly  # Interactive monthly review
```

Reviews guide you through the process and mark completion in `.meta/reviews.yaml`.

## File Structure

The CLI creates and manages this structure:

```
~/.local/share/dragonos/
├── 00_inbox/
├── 10_daily/
├── 20_projects/
├── 30_knowledge/
├── 40_governance/
├── 90_handwritten_raw/
├── 99_archive/
└── .meta/
    └── reviews.yaml
```
