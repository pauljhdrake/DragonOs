# DragonOS Strategy Session - 2026-06-14

## Summary

A strategic planning session on a freshly rebuilt laptop. No code was written. The session
focused on why the previous DragonOS didn't stick, what a redesigned version should look like,
and what to build first. A clear architecture emerged and the immediate next step was agreed.

---

## Why the Previous Version Didn't Stick

The existing CLI implementation is solid and the design principles are genuinely good. The
problem was architectural: DragonOS existed as a separate system from where work actually
happens. It required context-switching into the tool to capture, then going to Zoho for
calendar, then to email, then to an editor to think. For a fragmented schedule this overhead
defeats the purpose.

The mobile bridge (Syncthing + Obsidian) was also a persistent friction point -- the sync
was awkward and Obsidian on Android wasn't enjoyable. This broke the capture loop.

What is worth keeping from v1:
- The core data model (local-first, Markdown/YAML, filesystem)
- The neurodivergent-friendly design principles (no failure states, partial use produces value)
- The folder structure
- The existing CLI commands as a foundation

---

## New Architecture

The fundamental shift: **pull from where things already live** rather than requiring manual
entry into a separate system.

```
Mobile (Zoho apps -- capture tasks, calendar events, quick notes)
           ↕  Zoho API
    Dragon (Python, local on laptop/desktop)
    ├── Zoho sync layer (Calendar, Tasks, Mail, Books)
    ├── SQLite cache (fast local queries, works offline)
    ├── Local Markdown (knowledge/notes that don't belong in Zoho)
    ├── TUI (Textual)
    └── MCP server (Claude reads/writes tasks, calendar, notes)
```

### Mobile Bridge -- Solved Differently

The old approach (Syncthing + Obsidian) is gone. The new approach:

| Capture type | Tool | How it reaches Dragon |
|---|---|---|
| Quick thoughts / links | Zoho Mail share-to-self | Dragon watches an `inbox` label |
| Tasks | Zoho Tasks app | Dragon pulls via Zoho API |
| Handwritten notes / sketches | Zoho Notebook or Google Keep | Share/email to Dragon inbox |
| Photos of physical notes | Camera → share to Zoho Mail | Dragon inbox as attachment |

Key insight: Android's share sheet means any content from any app can reach a Zoho Mail
inbox label in two taps. One inbox label becomes the universal capture target -- nothing new
to sync or configure.

Zoho Tasks integrates directly with Zoho Calendar and the mobile app is solid. Worth
adopting for structured task capture alongside the existing calendar use.

### Zoho Integration

Paul already uses Zoho Mail, Zoho Calendar, and Zoho Books on his phone. These become the
live data layer Dragon pulls from. Zoho has a MCP server -- worth investigating whether this
can be used directly rather than building a custom sync layer.

### MCP Server

Dragon should expose an MCP server so Claude can directly query tasks, calendar, and notes
without being told. This changes the Claude--Paul collaboration significantly: Claude can
surface overdue items, check the calendar, and read inbox state autonomously.

### Notes and Knowledge

Current situation:
- Large Evernote archive (export blocked on Linux without workarounds -- `evernote-backup`
  Python tool may help, or defer until a Windows machine is available briefly)
- Tried Obsidian and Joplin; Joplin was closest
- Joplin imports Evernote ENEX directly
- Joplin sync deferred until home server is rebuilt (Nextcloud is the right backend)

Decision: defer the Evernote migration and Joplin sync until the home server (Ugreen NAS)
is back up with Nextcloud running. Local Markdown notes in Dragon's own structure in the
meantime.

### Language Choice

Considered rewriting in Rust (good TUI ecosystem via Ratatui, single binary, fast startup,
good learning vehicle). Decision: **stay with Python** because:
- Zoho API integrations are much easier in Python
- The real problem was architecture, not language
- Textual (Python) is already familiar from low-tide
- Rust learning can happen alongside rather than as a prerequisite

---

## What to Build Next

**First: the TUI.** Having a visual interface to work with will make everything else more
tangible and easier to develop iteratively. The existing CLI commands provide the underlying
logic; the TUI is a new interface layer on top.

Suggested TUI structure (Textual-based, one screen with panels):
- **Sidebar:** navigation -- Daily, Inbox, Projects, Tasks, Knowledge
- **Main panel:** context-sensitive content for selected section
- **Status bar:** today's date, inbox count, overdue task count
- **Briefing view:** default on open -- today's calendar (from Zoho), tasks due, inbox count

This session to be continued in the DragonOS repo once the TUI design is agreed.

---

## Dependencies and Deferred Items

| Item | Status | Blocker |
|---|---|---|
| Zoho API integration | Deferred | Design TUI first |
| Evernote → Joplin migration | Deferred | Home server / Nextcloud |
| Joplin sync | Deferred | Home server / Nextcloud |
| MCP server | Deferred | Core TUI first |
| Home server rebuild | Blocked | Hardware (Ugreen NAS) not yet purchased |
| Backup strategy | Urgent (this week) | Deferred from setup session |

---

## Context: Paul's Professional Life

DragonOS needs to serve a complex multi-domain professional life:
- **Drake Plastic Surgery Ltd (DPS):** clinical work at Elanic (Glasgow), Profile Aesthetic
  (Aberdeen, co-owned), Battersea Clinic. Medicolegal work. Academic work.
- **BlackDrake Ltd:** software/digital company. Main projects: Log (full-stack
  TS/Postgres/Redis/MinIO/Grafana/Prometheus in rootless Docker Compose), Alpaca (appraisal
  management tool).
- **Zoho stack:** Mail, Calendar, Books for business operations.

The work OS vision is to make all of this coherent and manageable without requiring constant
discipline. DragonOS is the tool that holds it together.

---

**Session completed:** 2026-06-14
**Next session:** TUI design and initial implementation -- continue within DragonOS repo
