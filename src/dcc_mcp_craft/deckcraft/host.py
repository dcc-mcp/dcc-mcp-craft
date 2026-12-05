"""DeckCraft's configuration over shared bounded, read-only CLI location hints."""

from pathlib import Path

from dcc_mcp_craft.common.host import resolve_cli as _resolve


def resolve_cli(configured: str | Path | None = None):
    return _resolve("deckcraft", configured)
