# DragonOS

A **local-first personal operating system** for cognitive and operational work —
designed for inconsistent use, fragmented attention, and complex lives.

Everything durable is a plain file on your disk. Cloud services (Zoho, Zotero) are
data layers it reads and writes, never the source of truth. The headline feature is
an **AI-synthesised daily briefing** that triages your day; the app runs standalone
and never needs a chat session to work.

## Quick start

```bash
cd cli && uv sync          # install into cli/.venv
dragon                     # today's briefing (default command)
dragon tui                 # the interactive dashboard
dragon add "an idea"       # zero-friction capture to the inbox
dragon new                 # create today's daily log
```

`dragon` is the CLI entry point (`dragonos_cli.main`). Put it on your PATH however
you like — e.g. a shell function pointing at `cli/.venv/bin/dragon`.

See [docs/workflow.md](docs/workflow.md) for the day-to-day guide and
[docs/session-plan-2026-07-26.md](docs/session-plan-2026-07-26.md) for the most
recent architecture notes.

## Commands

| Command | What it does |
|---|---|
| `dragon` | Show today's briefing (rule-based, or LLM-synthesised via `brief`) |
| `dragon tui` | Interactive dashboard — Briefing + Dashboard tabs |
| `dragon brief` | Synthesise today's briefing with the LLM → save + print (`--no-llm`, `--show`) |
| `dragon new` / `today` | Create / open today's daily log |
| `dragon log "…"` | Append a timestamped line to today's log (no editor) |
| `dragon add "…"` | Capture a note to the inbox |
| `dragon process` | Triage inbox items → task / project / knowledge / archive / delete |
| `dragon task …` | Add / list / complete / edit tasks (two-way with Zoho ToDo) |
| `dragon sync` | Pull email-to-self captures from Zoho; funnel emailed PDFs toward Zotero |
| `dragon cite "…"` | Search Zotero and get a pasteable `zotero://` link (`--into daily`) |
| `dragon zoho …` | One-time Zoho setup + connection status |
| `dragon review` / `inbox` / `projects` / `stale` / `unprocessed` | Review & housekeeping |

In the **TUI**, each card has scoped keys — e.g. on the Inbox card, `a` captures and
`p` processes an item (the same triage menu as `dragon process`), on the Tasks
card `space` completes and `a` adds, and on the Focus card `l` appends a
timestamped line to today's log.

## Integrations

- **AI briefing** — a pluggable `LLMProvider` (Claude today; swap via
  `DRAGONOS_LLM_PROVIDER` / `DRAGONOS_LLM_MODEL`) synthesises the day from your
  calendar, tasks, inbox, and reading. Falls back to a rule-based briefing offline.
- **Zoho (two-way)** — Calendar (read), ToDo tasks (read/write, the task source of
  truth, shared with mobile), and Mail (read, for email-to-self capture). Self-client
  OAuth; credentials in `~/.config/dragonos/`.
- **Zotero (read)** — the briefing surfaces a curated *To Read* collection and
  recently-added papers; `dragon cite` links notes back into the library. DragonOS is
  a reader only — ingestion into Zotero is handled by the filing system.

Getting PDFs *into* Zotero (the download/email → library pipeline) and the morning
`systemd` timers live **outside this repo** by design — DragonOS runs beside the
filing system, not over it. See the session plan for those pieces.

## Data model

Durable state is a folder tree of Markdown (default `~/.local/share/dragonos/`,
override with `DRAGONOS_HOME`):

```
00_inbox/           # zero-friction capture, awaiting triage
10_daily/           # daily logs
20_projects/        # active projects
30_knowledge/       # reference notes
40_governance/      # decisions, risks, incidents
90_handwritten_raw/ # photos of handwritten notes
99_archive/         # completed / archived items
.meta/              # reviews, briefings, sync state
```

The `dragonos/` directory in this repo is a sample of that structure; the docs and
full PRD live under [`docs/`](docs/).

## Philosophy

- Replace discipline with structure
- Partial, inconsistent use still produces value
- No failure states, no nagging
- You own your data — it's just files

## Status

Working daily driver: CLI + Textual TUI, AI briefing, two-way Zoho (calendar,
tasks, mail), and Zotero reading + citation linking. Actively developed.
