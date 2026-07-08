# DragonOS Build Session — 2026-07-08

A large build session that took DragonOS from "folder structure + basic CLI" to a
working, standalone personal OS with a Textual dashboard, an AI-synthesised daily
briefing, and live two-way Zoho integration (calendar, tasks, email capture).

Branch: `feature/textual-dashboard` (not yet merged to `main`).

---

## 1. What DragonOS is now

A **local-first, standalone** personal operating system:

- **The app never needs a chat session to work.** Claude-in-chat was a proving
  ground; the product uses Zoho's REST APIs and a pluggable LLM directly.
- **Zoho is the always-on cloud data layer** (calendar, tasks, mail). This solves
  the sync friction that killed the previous version — no Syncthing, no
  git-on-Android, no "laptop must be running". Capture on your phone; DragonOS
  pulls it whenever it next runs.
- **The briefing is the headline feature** (per PRD §8.1). Claude synthesises your
  day into a Markdown artifact the app displays.
- **Everything durable is a file** on the local filesystem.

```
Phone / web ──▶ Zoho (calendar · ToDo · mail)   ← always-on cloud layer
                     │  REST (self-client OAuth)
                     ▼
   DragonOS (laptop, standalone)
   ├── zoho/         REST clients: calendar, tasks (two-way), mail (read)
   ├── brief/        pluggable LLMProvider → synthesised briefing artifact
   ├── tasksource    one task backend (Zoho ToDo when connected, else local)
   ├── data/actions  local files: inbox, daily logs, focus
   └── tui/          Textual app: Briefing tab + Dashboard tab
```

---

## 2. What was built (commits)

| Commit | What |
|---|---|
| `43ac580` | Textual dashboard TUI, interactive cards (capture, tasks, focus, inbox) |
| `9a016c9` | Zoho **calendar** REST seam + **AI briefing** synthesis engine (pluggable LLM) |
| `a129c4b` | Fix: calendar events `range` wants `yyyyMMdd` date strings, not epoch ms |
| `ce69bc8` | Don't truncate calendar event titles; wrap them |
| `74d145b` | **Briefing view** as the TUI's default tab |
| `edc3a47` | **Zoho ToDo** as the two-way task source of truth |
| `3ec515e` | **`dragon sync`**: email catch-all capture from Zoho |
| `4303a65` | Task **editing** in the TUI (`e` key) |

---

## 3. How to use it

`dragon` is on PATH via a fish function (`~/.config/fish/functions/dragon.fish`)
that calls the editable venv binary. The app is run with `uv` from `cli/`.

### Commands
| Command | Does |
|---|---|
| `dragon tui` | The dashboard — opens on today's briefing |
| `dragon brief` | Synthesise today's briefing (LLM) → save + print |
| `dragon brief --show` | Reprint today's briefing (no API call) |
| `dragon brief --no-llm` | Rule-based briefing (offline / no key) |
| `dragon sync` | Pull email captures from Zoho DragonInbox → local inbox |
| `dragon zoho auth` | One-time Zoho self-client setup (calendar+tasks+mail) |
| `dragon zoho status` | Show connection + today's events |
| `dragon task add/list/done/delete` | Tasks (via Zoho ToDo when connected) |
| `dragon add "…"` | Quick capture to inbox |

### TUI keys
- `b` / `d` — Briefing / Dashboard tabs · `g` — generate briefing · `r` refresh · `q` quit
- Tasks card: `a` add · `e` edit · `space` complete (all sync two-way to Zoho ToDo)
- Inbox card: `a` capture · `enter` open in editor
- Focus card: `enter` set/edit today's focus

---

## 4. Zoho integration (reference)

- **Auth:** personal **Self Client** (api-console.zoho.eu). One-time grant code →
  refresh token, stored at `~/.config/dragonos/zoho.json` (0600). Access tokens
  cached at `~/.config/dragonos/zoho_token.json`; re-auth clears the cache.
- **Region:** EU (`*.zoho.eu`).
- **Scopes granted:** `ZohoCalendar.event.READ, ZohoCalendar.calendar.READ,
  ZohoMail.tasks.ALL, ZohoMail.accounts.READ, ZohoMail.messages.READ,
  ZohoMail.folders.READ`.
- **Calendar:** `GET calendar.zoho.eu/api/v1/calendars/{uid}/events?range={"start":"yyyyMMdd","end":"yyyyMMdd"}`.
- **Tasks (two-way = Zoho ToDo = Zoho Mail personal tasks):** `mail.zoho.eu/api/tasks/me`
  — list `GET`, add `POST {title,dueDate:DD/MM/YYYY}`, complete `PUT {id} {"status":"completed"}`,
  edit `PUT {id} {title,dueDate}`, delete `DELETE {id}`. No accountId needed.
- **Email capture:** send to the dedicated alias **`dragon@drakeplasticsurgery.com`**;
  a Zoho filter (`To contains dragon@… → move to DragonInbox folder`) files it;
  `dragon sync` reads new messages from that folder and writes them to `00_inbox/`,
  de-duplicating by message id in `.meta/synced_mail.json` (read-only, idempotent).

### Two capture paths
- **Tasks** → Zoho ToDo app (mobile) ⇄ DragonOS (both are clients of one store).
- **Everything else** → email to `dragon@…` → `dragon sync` → local inbox.

---

## 5. LLM / synthesis

- Pluggable `LLMProvider` (`brief/providers.py`). Today: `ClaudeProvider`
  (anthropic SDK). Swap later via env: `DRAGONOS_LLM_PROVIDER`, `DRAGONOS_LLM_MODEL`.
- Model in use: **`claude-sonnet-5`** (set via fish universal var
  `DRAGONOS_LLM_MODEL`). API key in `ANTHROPIC_API_KEY` (fish universal var),
  from a dedicated capped **"DragonOS"** Anthropic Console workspace.
- Briefing artifact written to `.meta/briefings/<date>.md`; rule-based fallback
  when the LLM is unavailable.
- **Intent:** replace the Claude API with a self-hosted/local LLM in time; the
  same provider abstraction is meant to serve Log and Alpaca too. (Discussion of
  local-LLM options deferred.)

---

## 6. Config & secret locations

- `~/.config/dragonos/zoho.json` — Zoho creds (0600)
- `~/.config/dragonos/zoho_token.json` — cached access token
- Fish universal vars — `ANTHROPIC_API_KEY`, `DRAGONOS_LLM_MODEL`
- `~/.local/share/dragonos/` — data (inbox, daily, briefings under `.meta/`)
- `~/.config/fish/functions/dragon.fish` — the `dragon` command shim

Note: the Bash environment used during development does not inherit fish universal
variables — run via `fish -c '…'` or let Paul run commands in his shell.

---

## 7. Next / deferred

- **Photos & handwriting:** email attachments → `90_handwritten_raw/` + Claude
  **vision** transcription (the phone-camera path). `dragon sync` currently handles
  text bodies only.
- **Morning schedule:** a systemd user timer to run `dragon brief` before you wake.
- **Email signature cruft:** light HTML→text stripping keeps sender signatures;
  refine when it grates.
- **Local LLM:** evaluate Ollama/etc. as a `ClaudeProvider` replacement (also for
  Log/Alpaca).
- **Merge** `feature/textual-dashboard` → `main` when ready.

---

**Session ended:** 2026-07-08. The system is usable for real daily work; the best
next step is to live with it and let friction surface priorities.
