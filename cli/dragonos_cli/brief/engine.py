"""Assemble the prompt, call the provider, and write the briefing artifact."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

from ..config import META_DIR
from .context import BriefingContext, gather_context, render_context_block
from .providers import LLMProvider

BRIEFING_DIR = META_DIR / "briefings"

SYSTEM_PROMPT = """\
You write the daily briefing for DragonOS, a local-first personal operating \
system for a user with a demanding, multi-domain professional life (clinical \
medicine, medico-legal work, running software companies) and a neurodivergent \
working style.

Design principles you must honour:
- No guilt, no nagging. Overdue items are stated plainly, never scolded.
- Surface what matters; name what is noise. The user is drowning in inputs — \
your value is judgement, not a data dump.
- Point to ONE thing worth doing, and the day's fixed anchor(s).
- Partial, inconsistent use is expected and fine.

Write concise GitHub-flavoured Markdown. Be warm but economical. Lead with the \
day and the single most important thing. Do not invent facts not present in the \
context. If the calendar is not connected, don't mention it. Reading (from Zotero) \
is low-pressure: if there's a to-read pile worth a nudge, mention it briefly; \
never let it compete with tasks or the day's anchor, and omit it entirely if \
there's nothing notable.\
"""

USER_TEMPLATE = """\
Here is today's raw context from my system. Write my briefing.

{context}

Produce: a short heading with the date; today's calendar anchor(s); the one \
focus/first action worth taking; a triaged view of tasks and inbox (call out \
what genuinely needs me vs what can wait or is noise); and anything that needs \
attention. Keep it tight.\
"""


def build_user_prompt(ctx: BriefingContext) -> str:
    return USER_TEMPLATE.format(context=render_context_block(ctx))


def generate(provider: LLMProvider, ctx: BriefingContext) -> str:
    """Synthesise the briefing via the LLM provider."""
    return provider.complete(SYSTEM_PROMPT, build_user_prompt(ctx))


def render_fallback(ctx: BriefingContext) -> str:
    """A plain, rule-based briefing for when no LLM is available (offline / no key).

    Not synthesised -- just organised. Honours 'partial use still produces value'.
    """
    out = [f"# 🐉 {ctx.weekday}, {ctx.date.strftime('%d %B %Y')}", ""]
    out.append("_(rule-based briefing — no LLM synthesis)_\n")

    if ctx.calendar_status == "connected":
        out.append("## Calendar")
        out += [f"- {l}" for l in ctx.calendar] or ["- Nothing scheduled"]
        out.append("")

    out.append("## Focus")
    out.append(ctx.focus or "_Not set — pick one thing that matters today._")
    out.append("")

    if ctx.overdue or ctx.today_tasks:
        out.append("## Needs you")
        for title, due in ctx.overdue:
            out.append(f"- ⚠ {title}" + (f" (overdue: {due})" if due else " (overdue)"))
        for title, _ in ctx.today_tasks:
            out.append(f"- ● {title} (today)")
        out.append("")

    if ctx.inbox:
        out.append(f"## Inbox ({len(ctx.inbox)})")
        out += [f"- {t} ({age})" for t, age in ctx.inbox[:5]]
        out.append("")

    if ctx.reading_toread or ctx.reading_recent:
        out.append("## Reading")
        for r in ctx.reading_toread[:5]:
            out.append(f"- 📖 {r}")
        for r in ctx.reading_recent[:3]:
            out.append(f"- ＋ {r} (new)")
        out.append("")

    if ctx.attention:
        out.append("## Attention")
        out += [f"- {a}" for a in ctx.attention]
        out.append("")

    return "\n".join(out).rstrip() + "\n"


def briefing_path(day: dt.date | None = None) -> Path:
    return BRIEFING_DIR / f"{(day or dt.date.today()).isoformat()}.md"


def write_briefing(text: str, day: dt.date | None = None) -> Path:
    BRIEFING_DIR.mkdir(parents=True, exist_ok=True)
    path = briefing_path(day)
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    path.write_text(text.rstrip() + f"\n\n---\n*Generated {stamp}*\n")
    return path


def latest_briefing() -> tuple[Path, str] | None:
    """Return (path, text) of today's briefing if it exists."""
    path = briefing_path()
    if path.exists():
        return path, path.read_text()
    return None


__all__ = [
    "gather_context",
    "generate",
    "render_fallback",
    "write_briefing",
    "briefing_path",
    "latest_briefing",
    "BRIEFING_DIR",
]
