# DragonOS Development Plan — 2026-07-26

Planning + build session. Sets direction for **morning automation**,
**filing-system integration**, and **Zotero integration**. The unifying idea:
DragonOS becomes the *cognitive layer over the filing pipeline Paul already built*,
rather than a parallel island with its own separate inbox.

---

## 0. Done this session (2026-07-26)

Both build targets shipped and verified. Tooling lives **outside the repo** (the
filing side runs beside DragonOS by design).

- ✅ **Morning briefing automation** — `~/.config/systemd/user/dragonos-brief.{service,timer}`
  runs `dragon brief` at **06:30 daily** (`Persistent=true`). Env solved via
  `fish -lc` (login fish already exports `ANTHROPIC_API_KEY` / `DRAGONOS_LLM_MODEL`
  — no EnvironmentFile, no secret duplicated). Enabled; one-shot run validated
  (exit 0, briefing saved).
- ✅ **Folder→Zotero outlet** — `~/.local/bin/zotero-ingest` (self-contained `uv`
  PEP-723 script, `pyzotero`). Per-file: DOI → **Journal Article** (Crossref
  metadata); no DOI → **Document** in the **"Unsorted"** collection, tagged
  `unsorted`. Imported files move to `~/Inbox/.imported/`. Creds in
  `~/.config/zotero-sync/config` (0600). Timer `zotero-ingest.timer` at 06:00 daily,
  enabled.
- ✅ **First real import** — the 8 backlogged PDFs → 4 articles (full metadata) +
  4 documents (Unsorted). Library now 283 top-level items. Funnel drained.
- ✅ **B1 — Zotero → briefing** — `cli/dragonos_cli/reading.py` (`ZoteroReader`) +
  a READING block in `brief/context.py` / `brief/engine.py`. Two strands: a curated
  **"To Read"** collection + recently-added (deduped against To Read). LLM guided to
  treat reading as low-pressure; rule-based fallback also renders it. Verified live.
  - **Read source = Zotero Web API** (decided mid-build). Testing showed the local
    `zotero.sqlite` lags the cloud until Zotero desktop syncs — bad for a headless
    06:30 brief. The reader now hits the same Web API ingestion uses (stdlib
    `urllib`, no new dep; creds from `~/.config/zotero-sync/config`). Always current,
    fully headless. Best-effort: no key / offline → reading is simply absent.
  - **To-read convention = a dedicated "To Read" collection** (distinct from the
    "Unsorted" filing-nudge collection). Created in Zotero.

- ✅ **B2 — emailed-PDF funnel drop** — `dragon sync` now downloads PDF attachments
  from DragonInbox messages (`zoho/mail.py`: `list_attachments` + `download_attachment`,
  verified against the live Zoho API) and writes them into the article funnel
  (`~/Inbox/Articles`, override `DRAGONOS_ARTICLE_FUNNEL`). So emailing yourself a
  paper lands it in Zotero next morning via `zotero-ingest`. A message that is *just*
  a PDF skips the redundant inbox note; a note+PDF keeps the note, annotated with what
  was funnelled. Tested end-to-end against a real message.

- ✅ **D — notes ↔ citations** — `dragon cite <query>` searches the library (Web API,
  title/creator/year) and prints pasteable Markdown links back into Zotero
  (`zotero://select/library/items/<key>`), with author/journal/year summaries. Copies
  the top match to the clipboard (`wl-copy`/`xclip`), and `--into daily` appends it
  under a References section in today's log. `reading.py` gained a `Citation` type +
  `search()`.

**The Zotero arc is complete** (ingest → library → briefing → citations). Remaining
nice-to-have only: signature stripping on email captures (the funnel test surfaced
the usual signature cruft).

---

## 1. The wider system DragonOS should plug into

Already running on the machine, outside DragonOS:

```
~/Downloads ──clean-downloads (systemd timer)──▶ ~/Inbox/Articles ──▶ Zotero (watch folder)
                                              └▶ ~/Inbox/Review (manual triage)
~/Documents/{BlackDrake, DPS, Personal}   ← deliberate filing tree
~/Zotero                                   ← 566 items, 18 collections, acct pauljhdrake
```

DragonOS today knows none of this. Its inbox is a separate island at
`~/.local/share/dragonos/00_inbox`. The goal of this work is to connect them.

Reference: `~/.claude/projects/-home-pdrake/memory/project_laptop_organisation.md`
documents the filing system and the `clean-downloads` pipeline.

---

## 2. Workstreams

### A. Morning automation  *(smallest, ship first)*
A systemd **user** timer runs `dragon brief` early (~06:30) so the synthesised
briefing is waiting when the TUI opens — no cold API call at open time.

- New units: `~/.config/systemd/user/dragonos-brief.{service,timer}`.
- Model on the existing `clean-downloads.{service,timer}` pattern.
- `ExecStart` must run the venv binary with the fish universal-var environment
  (`ANTHROPIC_API_KEY`, `DRAGONOS_LLM_MODEL`) available — systemd user services do
  **not** inherit fish universal vars. Options: an `EnvironmentFile`, or a wrapper
  that sources them. **Decide the env-injection approach.**
- Persist across sleep: `Persistent=true` so a missed morning still fires on wake.

**Cleanup first:** two overlapping timers exist —
`clean-downloads` (ExecStart `~/.local/bin/clean-downloads`, "Move PDFs from
Downloads to Zotero inbox") and `downloads-cleanup` (ExecStart
`~/.local/bin/cleanup-downloads`, "Downloads folder cleanup"). Two different
scripts, probably legacy duplication. Reconcile before adding a third unit.

### B. DragonOS ↔ Zotero  *(decided 2026-07-26: reader + funnel drop)*

**Settled model.** The either/or ("read vs push") dissolved into a clean split:

- **Ingestion belongs to the filing system, not DragonOS.** There is ONE
  ingestion funnel — `~/Inbox/Articles` → Zotero — and both feeders use it:
  Downloads (via `clean-downloads`) and emailed articles.
- **DragonOS is a Zotero *reader* only.** It never calls the Zotero API. Its sole
  "write" is dropping an emailed PDF attachment into `~/Inbox/Articles` — the same
  funnel — so ingestion stays uniform and DragonOS stays *beside*, not controlling.

**B1 — Read/surface (DragonOS work):** a `ZoteroProvider` reads
`~/Zotero/zotero.sqlite` and feeds the briefing.
- **Read-only / immutable open** (`file:...?immutable=1` or a temp copy) so it's
  safe while the Zotero app holds the DB.
- Plugs into `brief/context.py`: add fields to `BriefingContext` (e.g.
  `reading_recent`, `reading_toread`), a `_zotero_lines()` helper mirroring the
  defensive `_calendar_lines()` (never break the briefing), and a READING section
  in `render_context_block()`.
- **Two strands (Paul chose "both"):** recently-added (by `dateAdded`) + a to-read
  set. To-read convention still undecided (see §3).
- Since Zotero now holds mixed content (Option A), surfacing can distinguish
  **papers** (Journal Article) from **documents** (Report/Document) by item type,
  and can call out the "Unsorted" inbox collection as its own gentle nudge.

**B2 — Funnel drop (DragonOS work, small):** `dragon sync` writes *any* emailed
PDF attachment to a single ingestion inbox and lets the filing system classify it
— DragonOS does **not** decide article-vs-not. No Zotero coupling. (Non-PDF / link
captures stay as normal inbox items in `00_inbox`.)
- **Email = intentional keep.** You don't email yourself junk, so emailed PDFs skip
  the SKIP/junk/dedup triage that Downloads needs — they only need routing, not
  filtering. (Downloads is where junk/dup filtering earns its keep.)
- Drop target should be a staging inbox the classifier reads (e.g. `~/Inbox/` root
  or a new `~/Inbox/Incoming`), **not** `~/Inbox/Articles` directly — otherwise a
  non-academic PDF gets mis-treated as an article. Final folder choice is a
  filing-system detail (see B').

### B'. Folder → Zotero outlet  *(FILING-SYSTEM work, NOT DragonOS — the missing piece)*

The funnel currently has **no outlet**: stock Zotero 7 has no watch-folder, no
plugin is installed, and the 8 PDFs in `~/Inbox/Articles` were never imported
(raw filenames, library's newest item is 2025-12-26). This is the unfinished
"push to Zotero." **Decided: build it in the filing system via the Zotero Web API
(`pyzotero`)** so it runs headless (no Zotero app needed — works with the morning
timer).

**Zotero is the single reference library (decided 2026-07-26: Option A)** — not
academic-only. The outlet classifies each incoming PDF and imports *everything*:
- **Academic** (DOI / abstract / publisher detected) → Zotero as a
  **Journal Article**, with metadata fetched by DOI where possible.
- **Non-academic but referenceable** (report, guideline, chapter) → Zotero as a
  **Document / Report** item, dropped into an **"Inbox"/"Unsorted" collection**
  (or tagged `unsorted`) for Paul to categorise later. Filename → title.
- Reuse `clean-downloads`' existing detection layers for the article/non-article
  call, rather than a second classifier.

Extend `clean-downloads` or add a sibling script that imports the staging inbox,
imports into Zotero, and moves imported files out. Prerequisite to B1's "recently
added" strand meaning anything.

### C. ~~Filing-system control~~  *(CUT — decided 2026-07-26)*
DragonOS will **not** file into `~/Documents/…` or manage the filing tree. The
filing system (`clean-downloads`, etc.) runs *beside* DragonOS, independently.
DragonOS reads; it does not control. The one exception is the article funnel drop
in workstream B, which is a plain file write into the filing system's inbox, not
control of it.

### D. Notes ↔ citations  *(depends on B)*
Link DragonOS daily/knowledge notes to Zotero items.

- `zotero://select/items/<key>` deep links + item keys so a note can cite a paper
  and jump back into Zotero.
- Better BibTeX would give stable cite keys but is **not installed** — not
  required to start.

---

## 3. Open decisions / blockers

**Resolved 2026-07-26:**
- DragonOS = Zotero **reader** only; emailed articles feed the `~/Inbox/Articles`
  funnel, no direct Zotero push (workstream C control is **cut**).
- The missing folder→Zotero outlet is a **filing-system** job, built via the
  **Zotero Web API (`pyzotero`, headless)** — see B'.

**Still open (need Paul):**
1. **No "to-read" convention exists.** Collections are topic/module-based; there's
   no `_ToRead` collection or `to-read` tag. Decide: a dedicated collection, a tag,
   or derive to-read from unread PDF attachments. Needed for B1's second strand.
2. **Zotero Web API credentials** — B' needs a userID + API key from
   zotero.org/settings/keys (write access). Local sync key not found in prefs.
3. **Morning-brief env injection** — how the systemd service gets the API key and
   model (EnvironmentFile vs wrapper). See A.
4. **Duplicate download timers** — reconcile `clean-downloads` vs
   `downloads-cleanup` before adding the brief timer.

---

## 4. Recommended sequencing

1. **A — morning timer** (after reconciling the duplicate timers). Fast, isolated,
   daily payoff. Independent of everything else.
2. **B' — folder→Zotero outlet** (filing system, `pyzotero`). Unblocks real reading
   data; finishes the long-unfinished ingestion.
3. **B1 — Zotero → briefing** (once B' produces imports and a to-read convention is
   chosen). The Zotero read seam.
4. **B2 — funnel drop for emailed PDFs** (small DragonOS change).
5. **D — notes ↔ citations** (builds on B1's seam).

---

## 5. Key files for the build

- `cli/dragonos_cli/brief/context.py` — briefing context seam (add Zotero fields +
  `_zotero_lines()`, render a READING block).
- `cli/dragonos_cli/brief/providers.py` — pattern for a pluggable provider (Zotero
  seam can follow the same shape, though it's local not LLM).
- `cli/dragonos_cli/commands/process.py` — where filing logic lands.
- `cli/dragonos_cli/config.py` — add paths for `~/Documents`, `~/Inbox`, `~/Zotero`.
- `~/.config/systemd/user/clean-downloads.{service,timer}` — template for the brief
  timer.
