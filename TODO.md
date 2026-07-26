# DragonOS — Development Status

A working daily driver: CLI + Textual TUI, AI-synthesised briefing, two-way Zoho
(calendar / tasks / mail), and Zotero reading + citations. This file is the lean,
forward-looking list — history lives in `docs/session-summary-*.md` and
`docs/session-plan-2026-07-26.md`.

## Working today

- CLI (`dragon …`) + Textual dashboard (`dragon tui`)
- AI briefing (pluggable LLM; rule-based fallback offline) + morning `systemd` timer
- Inbox capture & triage — CLI and in-TUI (`p`): task / project / knowledge / archive / delete
- Tasks two-way with Zoho ToDo; Zoho calendar + email-to-self capture
- Zotero: reading strand in the briefing, `dragon cite`, emailed-PDF → funnel → library

## Next / open

- [ ] **Signature stripping** on email captures — sender signatures bleed into notes
- [ ] **Tasks in daily logs** — parse `- [ ]` items from daily logs into the briefing
- [ ] **`dragon search <term>`** — full-text across notes ("where did I write about X?")
- [ ] **Project management** — add tasks directly to projects; project templates
- [ ] **Handwriting → digital** — emailed photo attachments → `90_handwritten_raw/` +
      vision transcription (the phone-camera path; `dragon sync` handles text/PDF today)
- [ ] **Local LLM provider** — evaluate Ollama etc. behind the existing `LLMProvider` seam

## Open questions

- Mobile workflow — Obsidian mobile is tolerated, not loved. Lean harder into
  CLI + email capture, or find a better mobile path?
- Evening reflection — keep optional; make skipping frictionless and guilt-free.
- Morning routine timing — schedule is erratic; keep the briefing quick and flexible.

## Someday / maybe

- Local-only web interface or PWA
- Analytics / insights from daily logs; habit tracking
- Voice capture + transcription

## Design principles (load-bearing)

- Replace discipline with structure
- Partial, inconsistent use still produces value
- No failure states, no nagging
- Local-first — you own your data (it's just files)
- Built for an ADHD / neurodivergent working style
