# DragonOS Quick Reference

## Daily Commands

```bash
dragon              # Show briefing (focus, tasks, yesterday's wins) 🐉
dragon new          # Create today's log (opens in editor)
dragon today        # Open today's log
dragon add "text"   # Capture to inbox
```

**Dragon Display Options:**
```bash
dragon                      # Default: emoji dragon 🐉
DRAGONOS_DRAGON=ascii dragon  # ASCII art dragon
DRAGONOS_DRAGON=none dragon   # No dragon (minimal)
```

To make it permanent, add to your shell config:
```bash
export DRAGONOS_DRAGON=ascii  # or emoji, or none
```

## Task Management

```bash
dragon task add     # Add a task (prompts for due date)
dragon task list    # List all pending tasks
dragon task done <id>  # Complete a task
```

## Processing

```bash
dragon process      # Process inbox items interactively
dragon inbox        # List inbox items
dragon projects     # List active projects
dragon stale        # Show forgotten items (7+ days untouched)
dragon unprocessed  # Show handwritten notes needing processing
```

## Weekly/Monthly Reviews

```bash
dragon review weekly    # Guided weekly review
dragon review monthly   # Guided monthly review
```

## Typical Day

**Morning (2 min):**
```bash
dragon              # See your briefing, yesterday's wins, today's tasks
dragon new          # Set today's focus
```

**Throughout the day:**
```bash
dragon add "remember to call Bob"
dragon add "idea for project X"
dragon task add     # Add tasks with optional due dates
```
Or capture via Obsidian on phone.

**End of day (optional):**
Open today's log, check off tasks (`- [x]`), note what carries forward.

## Weekly Review

When `dragon` shows "Weekly review due":
```bash
dragon review weekly
```
Follow the prompts:
1. Process inbox with `dragon process`
2. Check projects, update statuses
3. Review stale items
4. Process handwritten notes

This is where the system compounds!

## Folder Structure

```
~/.local/share/dragonos/
├── 00_inbox/         # Dump everything here
├── 10_daily/         # Daily logs (YYYY-MM-DD.md)
├── 20_projects/      # Active projects
├── 30_knowledge/     # Reference notes
├── 40_governance/    # Decisions, risks, incidents
├── 90_handwritten_raw/   # Photos of handwritten notes
└── 99_archive/       # Completed/abandoned items
```

## Handwritten Notes

**On Android (easiest method):**
1. Take photo with camera app
2. Open Obsidian → `90_handwritten_raw/` → Create note
3. Long-press in note → **Paste** (image from clipboard)
4. Syncthing syncs automatically

**Alternative:** Take photo → Share → Obsidian → Choose folder

**On desktop:**
```bash
dragon unprocessed            # List what needs processing
dragon process handwritten    # Get instructions
```

## Tips

- **Inbox is sacred** - no categorization, just capture
- **One focus per day** - don't overplan
- **Tasks with due dates** - use the briefing to stay on track
- **Weekly review is where it compounds** - don't skip it
- **Abandoned is okay** - projects can be abandoned without guilt
- **Bad weeks happen** - just run `dragon` when you return, it'll catch you up
