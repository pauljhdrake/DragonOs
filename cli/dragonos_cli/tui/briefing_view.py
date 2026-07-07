"""The Briefing view -- the TUI's default surface.

Renders today's synthesised briefing artifact (.meta/briefings/<date>.md) and can
generate it in-app (`g`) via the same engine the `dragon brief` command uses. The
LLM call runs in a worker thread so the UI never blocks.
"""

from __future__ import annotations

from textual import work
from textual.containers import VerticalScroll
from textual.widgets import Markdown

EMPTY = (
    "# No briefing yet\n\n"
    "Press **g** to generate today's briefing, or run `dragon brief` in a terminal."
)


class BriefingView(VerticalScroll):
    """Scrollable Markdown of today's briefing."""

    def compose(self):
        yield Markdown(EMPTY, id="briefing-md")

    def on_mount(self) -> None:
        self.load()

    def _md(self) -> Markdown:
        return self.query_one("#briefing-md", Markdown)

    def load(self) -> None:
        """Show today's saved briefing, or the empty-state hint."""
        from ..brief.engine import latest_briefing

        existing = latest_briefing()
        self._md().update(existing[1] if existing else EMPTY)

    @work(exclusive=True, thread=True)
    def generate(self) -> None:
        """Synthesise a fresh briefing (LLM, in a thread) and display it."""
        from ..brief.context import gather_context
        from ..brief.engine import generate as synth
        from ..brief.engine import render_fallback, write_briefing
        from ..brief.providers import LLMProviderError, get_llm_provider

        self.app.call_from_thread(self._md().update, "_Synthesising today's briefing…_")
        try:
            ctx = gather_context()
            try:
                text = synth(get_llm_provider(), ctx)
            except LLMProviderError as exc:
                text = (
                    f"> ⚠ LLM unavailable ({exc}) — rule-based briefing.\n\n"
                    + render_fallback(ctx)
                )
            write_briefing(text)
        except Exception as exc:  # never crash the app on a bad briefing
            text = f"# Briefing failed\n\n```\n{exc}\n```"
        self.app.call_from_thread(self._md().update, text)
