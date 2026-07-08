"""Briefing synthesis for DragonOS.

The synthesis engine is deliberately provider-agnostic: it gathers context from
local files (and Zoho, when configured), hands it to an LLMProvider, and writes
the result to the filesystem. The provider is swappable -- Claude today, a
self-hosted local model later -- so DragonOS never hard-depends on one vendor,
and never requires an interactive chat session to produce a briefing.
"""
