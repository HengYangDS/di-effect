"""Compatibility wrapper for SSOT refactor signal collectors.

Prefer imports from ``scripts.maintenance.refactor_ssot_signals``.
"""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import refactor_ssot_signals

# ============================================================================
# Types and Constants
# ============================================================================

_LEGACY_NAME_MAP = {
    '_collect_ssot_shadow_signals': 'collect_ssot_shadow_signals',
    '_markdown_primary_heading_key': 'markdown_primary_heading_key',
    '_slugify_shadow_key': 'slugify_shadow_key',
}

# ============================================================================
# Helpers
# ============================================================================


def __getattr__(name: str):
    """Delegate unknown attributes to the public module."""
    legacy = _LEGACY_NAME_MAP.get(name)
    if legacy is not None:
        return getattr(refactor_ssot_signals, legacy)
    return getattr(refactor_ssot_signals, name)
