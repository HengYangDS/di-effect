"""Compatibility wrapper for structural refactor signal collectors.

Prefer imports from ``scripts.maintenance.refactor_structural_signals``.
"""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import refactor_structural_signals

# ============================================================================
# Types and Constants
# ============================================================================

_LEGACY_NAME_MAP = {
    '_collect_dry_duplicate_signals': 'collect_dry_duplicate_signals',
    '_collect_semantic_clone_signals': 'collect_semantic_clone_signals',
    '_collect_solid_signals': 'collect_solid_signals',
    '_collect_shim_reexport_signals': 'collect_shim_reexport_signals',
}

# ============================================================================
# Helpers
# ============================================================================


def __getattr__(name: str):
    """Delegate unknown attributes to the public module."""
    legacy = _LEGACY_NAME_MAP.get(name)
    if legacy is not None:
        return getattr(refactor_structural_signals, legacy)
    return getattr(refactor_structural_signals, name)
