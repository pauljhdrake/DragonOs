"""Zoho integration for the DragonOS TUI.

The TUI is a standalone app and cannot use the claude.ai MCP connector, so it
talks to Zoho's REST API directly using a personal self-client OAuth token.
Credentials live under ~/.config/dragonos/ (see config.py).
"""
