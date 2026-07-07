"""Pluggable LLM providers for briefing synthesis.

Add a new backend (e.g. a local Ollama model) by implementing LLMProvider and
registering it in get_llm_provider(). Nothing else in DragonOS changes.
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod

DEFAULT_MODEL = "claude-opus-4-8"


class LLMProviderError(RuntimeError):
    """Raised when a provider can't produce a completion."""


class LLMProvider(ABC):
    """Minimal interface: one system prompt + one user prompt -> text."""

    name: str = "llm"

    @abstractmethod
    def complete(self, system: str, prompt: str, *, max_tokens: int = 3000) -> str:
        ...


class ClaudeProvider(LLMProvider):
    """Anthropic Claude via the official SDK.

    Credentials resolve from the environment (ANTHROPIC_API_KEY) or an
    `ant auth login` profile -- the zero-arg client handles both.
    """

    name = "claude"

    def __init__(self, model: str = DEFAULT_MODEL):
        self.model = model
        try:
            import anthropic  # imported lazily so the CLI works without it
        except ModuleNotFoundError as exc:  # pragma: no cover
            raise LLMProviderError(
                "The 'anthropic' package isn't installed. Run: uv sync"
            ) from exc
        self._anthropic = anthropic
        self._client = anthropic.Anthropic()

    def complete(self, system: str, prompt: str, *, max_tokens: int = 3000) -> str:
        try:
            resp = self._client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                thinking={"type": "adaptive"},
                system=system,
                messages=[{"role": "user", "content": prompt}],
            )
        except self._anthropic.APIError as exc:
            raise LLMProviderError(f"Claude request failed: {exc}") from exc

        text = "".join(b.text for b in resp.content if b.type == "text").strip()
        if not text:
            raise LLMProviderError("Claude returned no text (possibly a refusal).")
        return text


def get_llm_provider() -> LLMProvider:
    """Return the configured provider. Env-overridable so local models slot in.

    DRAGONOS_LLM_PROVIDER (default 'claude'), DRAGONOS_LLM_MODEL (default the
    provider's default model).
    """
    kind = os.environ.get("DRAGONOS_LLM_PROVIDER", "claude").lower()
    model = os.environ.get("DRAGONOS_LLM_MODEL")
    if kind == "claude":
        return ClaudeProvider(model=model or DEFAULT_MODEL)
    raise LLMProviderError(
        f"Unknown LLM provider '{kind}'. Supported: claude. "
        "(A local provider will be added later.)"
    )
