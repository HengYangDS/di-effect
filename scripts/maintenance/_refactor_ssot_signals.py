"""Compatibility wrapper for SSOT refactor signal collectors.

Prefer imports from ``scripts.maintenance.refactor_ssot_signals``.
"""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import refactor_ssot_signals as _public

# ============================================================================
# Helpers
# ============================================================================

collect_ssot_shadow_signals = _public.collect_ssot_shadow_signals
markdown_primary_heading_key = _public.markdown_primary_heading_key
slugify_shadow_key = _public.slugify_shadow_key

# Backward-compatible aliases for legacy imports.
_collect_ssot_shadow_signals = collect_ssot_shadow_signals
_markdown_primary_heading_key = markdown_primary_heading_key
_slugify_shadow_key = slugify_shadow_key


def __getattr__(name: str):
    """Delegate unknown attributes to the public module."""
    return getattr(_public, name)
