# DragonOS Workflow Guide

This document describes how to use DragonOS day-to-day. The system is designed to survive your worst days, not just your best ones.

## Design Principles

- **Capture**: near-zero friction
- **Daily use**: under 5 minutes on bad days
- **Weekly review**: optional but valuable
- **Recovery**: easy to resume after weeks of neglect

---

## Daily Workflow

### Morning (2-3 minutes)

1. Open or create today's daily log (`dragon new` or `dragon today`)
2. Answer one question: **"What matters most today?"**
3. Optionally scan: stale projects, unprocessed inbox items

That's it. Don't plan the whole day. Just name the focus.

### Throughout the Day

**Capture everything to inbox.** Text, photos, voice memos (transcribed later), whatever. No decisions about where it goes.

```bash
dragon add "thought or task or idea"
```

The inbox is a guilt-free dumping ground. If you're actively working on a project, update it directly. But if that feels like friction, inbox it and link later.

### End of Day (2 minutes, optional)

Return to the daily log:
- Check off what got done
- One line: what carries forward tomorrow?
- Optional: energy level, mood, reflection

Skipping this is fine. The daily log is still useful as a morning artifact even without closing the loop.

---

## Weekly Review (15-30 minutes)

This is where the system compounds. Not daily - that's unsustainable.

```bash
dragon review weekly
```

### What to do:

1. **Process inbox** - each item becomes:
   - A project task
   - A knowledge note
   - A governance decision
   - Or deleted

2. **Scan projects** - update statuses, note what's stalled, identify what's blocked vs. forgotten

3. **Check resurface list** - stale items, orphaned notes, unprocessed handwritten pages

4. **Reflect** (optional) - what patterns do you see this week?

---

## Monthly Review (30-60 minutes)

```bash
dragon review monthly
```

### What to do:

1. **Archive** completed or abandoned projects
2. **Review governance log** - decisions made, risks accepted
3. **Scan daily logs** - look for recurring themes, energy patterns
4. **Adjust** - are the templates working? What's friction?

---

## The "Bad Week" Protocol

You will have weeks where you don't touch the system. This is expected, not failure.

When you return:

1. **Don't** try to reconstruct what happened
2. Create today's daily log as if starting fresh
3. Run `dragon stale` - let the system tell you what needs attention
4. Process inbox - it caught what you threw at it

The key insight: **the inbox and sync kept working even when you didn't.** Your phone captured things. They're waiting for you. No guilt, no backlog shame spiral.

---

## Handwritten Notes Workflow

DragonOS supports handwritten notes captured via Obsidian mobile:

### Capture on Phone (Android)

**Method 1: Paste Image (Easiest)**
1. Take photo with camera app
2. Open Obsidian → `90_handwritten_raw/`
3. Create or open a note
4. Long-press in the note → **Paste**
5. Image embeds automatically from clipboard
6. Syncs via Syncthing

**Method 2: Image Markdown Syntax**
1. Take photo with camera app (saved to DCIM/Camera)
2. Open Obsidian → `90_handwritten_raw/`
3. Create a note
4. Type: `![[]]` (two square brackets)
5. Between the brackets, start typing the image filename
6. Obsidian will suggest images from your vault
7. Or manually type the full path: `![](path/to/image.jpg)`

**Method 3: Share to Obsidian**
1. Take photo with camera app
2. Open the photo in Gallery
3. Tap Share → Obsidian
4. Choose `90_handwritten_raw/` folder
5. Obsidian creates a note with the image
6. Syncs via Syncthing

**Method 4: File Manager**
1. Take photo with camera app
2. Use a file manager app to copy/move the image
3. Navigate to your Obsidian vault folder
4. Paste into `90_handwritten_raw/` or vault's attachment folder
5. In Obsidian, create note and link: `![](image-name.jpg)`

### Process on Desktop

```bash
dragon unprocessed           # See what needs processing
dragon process handwritten   # Get instructions
```

Then manually:
1. Open the note with the photo (or use `dragon unprocessed` to list them)
2. Extract key points into the note text
3. Add frontmatter: `processed: true` when done

The photo stays as a reference, but the text makes it searchable and actionable.

---

## CLI Commands Reference

| Command | Purpose |
|---------|---------|
| `dragon` | Show daily briefing (focus, tasks, inbox, wins from yesterday) |
| `dragon new` | Create today's daily log |
| `dragon add "text"` | Capture to inbox |
| `dragon today` | Show/edit today's log |
| `dragon task add` | Add a task (with optional due date) |
| `dragon task list` | List all pending tasks |
| `dragon task done <id>` | Complete a task |
| `dragon process` | Process inbox items interactively |
| `dragon inbox` | List inbox items |
| `dragon projects` | List active projects with last-touched date |
| `dragon stale` | List items not touched in N days |
| `dragon unprocessed` | Handwritten notes needing extraction |
| `dragon review weekly` | Start weekly review process |
| `dragon review monthly` | Start monthly review process |

---

## Reminders

The system tracks when you last completed reviews:

```
dragonos/.meta/reviews.yaml
```

When overdue, running any `dragon` command shows a gentle nudge:

```
Weekly review due (last: 5 days ago)
  Run: dragon review weekly
```

Optional: set up a system notification (cron/systemd timer) for active reminders.

---

## The Minimal Viable Habit

If you do nothing else:

1. **Morning**: Name one focus
2. **Throughout**: Dump to inbox
3. **Weekly-ish**: Process inbox, check stale

That's the load-bearing structure. Everything else is enhancement.
