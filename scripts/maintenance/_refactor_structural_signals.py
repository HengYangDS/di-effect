"""Compatibility wrapper for structural refactor signal collectors.

Prefer imports from ``scripts.maintenance.refactor_structural_signals``.
"""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import refactor_structural_signals as _public

# ============================================================================
# Helpers
# ============================================================================

collect_dry_duplicate_signals = _public.collect_dry_duplicate_signals
collect_semantic_clone_signals = _public.collect_semantic_clone_signals
collect_solid_signals = _public.collect_solid_signals
collect_shim_reexport_signals = _public.collect_shim_reexport_signals

# Backward-compatible aliases for legacy imports.
_collect_dry_duplicate_signals = collect_dry_duplicate_signals
_collect_semantic_clone_signals = collect_semantic_clone_signals
_collect_solid_signals = collect_solid_signals
_collect_shim_reexport_signals = collect_shim_reexport_signals


def __getattr__(name: str):
    """Delegate unknown attributes to the public module."""
    return getattr(_public, name)
