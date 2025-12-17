# DragonOS Quick Reference

## Daily Commands

```bash
dragon              # Show briefing
dragon new          # Create today's log (opens in editor)
dragon today        # Open today's log
dragon add "text"   # Capture to inbox
```

## Review Commands

```bash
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
dragon new
```
Write one focus for the day. Done.

**Throughout the day:**
```bash
dragon add "remember to call Bob"
dragon add "idea for project X"
```
Or capture via Obsidian on phone.

**End of day (optional):**
Open today's log, check off tasks, note what carries forward.

## Weekly Review

When `dragon` shows "Weekly review due":
```bash
dragon review weekly
```
Follow the prompts. Process inbox, check projects, clear the backlog.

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

## Tips

- **Inbox is sacred** - no categorization, just capture
- **One focus per day** - don't overplan
- **Weekly review is where it compounds** - don't skip it
- **Abandoned is okay** - projects can be abandoned without guilt
- **Bad weeks happen** - just run `dragon` when you return, it'll catch you up
