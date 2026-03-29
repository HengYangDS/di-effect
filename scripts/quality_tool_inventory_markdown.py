"""Compatibility wrappers for shared quality tooling inventory Markdown helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from scripts._shared.quality_tool_inventory_markdown import render_quality_tool_inventory_markdown

# ============================================================================
# Helpers
# ============================================================================


def _render_quality_tool_inventory_markdown_surface(payload: Dict[str, object]) -> str:
    """Render quality tooling inventory payload through the compatibility surface."""
    return render_quality_tool_inventory_markdown(payload)
