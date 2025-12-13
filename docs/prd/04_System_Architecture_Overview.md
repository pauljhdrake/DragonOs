# 4. System Architecture Overview

## 4.1 High-Level Architecture

DragonOS is built around a single source of truth:

- A local filesystem directory (dragonos/)
- Markdown files + attachments
- Optional YAML frontmatter

Interfaces operate *on top* of this filesystem:

- CLI/TUI
- Code editor (Zed)
- Mobile capture client
- Joplin
- Future GUI

## 4.2 Architectural Principles

- Local-first
- Offline-capable
- Human-readable data
- Tool-agnostic
- Incrementally extensible
