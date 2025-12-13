# DragonOS

A local-first personal operating system for cognitive and operational work.

Designed for inconsistent use, fragmented attention, and complex lives.

## Quick Start

```bash
dragon new          # Create today's daily log
dragon add "idea"   # Capture to inbox
dragon              # Show briefing
```

See [docs/workflow.md](docs/workflow.md) for the full usage guide.

## Structure

```
DragonOS_PRD_v1/
├── README.md                 # You are here
├── docs/
│   ├── workflow.md           # How to use DragonOS day-to-day
│   └── prd/                  # Product Requirements Document
│       ├── 01_Vision_and_Context.md
│       ├── 02_Target_User_and_Use_Cases.md
│       ├── 03_Product_Goals_and_Non_Goals.md
│       ├── 04_System_Architecture_Overview.md
│       ├── 05_Data_Model_and_Folder_Structure.md
│       ├── 06_Core_Modules_Detailed.md
│       ├── 07_Sync_and_Data_Ownership.md
│       ├── 08_Interfaces_and_User_Interaction.md
│       ├── 09_Handwriting_to_Digital_Workflow.md
│       ├── 10_Neurodivergent_Design_Principles.md
│       ├── 11_Security_and_Privacy.md
│       └── 12_Roadmap_and_Phased_Delivery.md
└── dragonos/                 # The actual data directory
    ├── 00_inbox/             # Zero-friction capture
    ├── 10_daily/             # Daily logs
    ├── 20_projects/          # Active projects
    ├── 30_knowledge/         # Reference notes
    ├── 40_governance/        # Decisions, risks, incidents
    ├── 90_handwritten_raw/   # Photos of handwritten notes
    ├── 99_archive/           # Completed/abandoned items
    └── .meta/                # System tracking (reviews, etc.)
```

## Philosophy

- Replace discipline with structure
- Partial use still produces value
- No failure states
- You own your data

## Status

Phase 1: Folder structure and templates (current)

Next: CLI/TUI implementation
