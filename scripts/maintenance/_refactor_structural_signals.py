"""Compatibility wrapper for structural refactor signal collectors.

Prefer imports from ``scripts.maintenance.refactor_structural_signals``.
"""

# ============================================================================
# Exports
# ============================================================================

from scripts.maintenance.refactor_structural_signals import collect_dry_duplicate_signals
from scripts.maintenance.refactor_structural_signals import collect_semantic_clone_signals
from scripts.maintenance.refactor_structural_signals import collect_shim_reexport_signals
from scripts.maintenance.refactor_structural_signals import collect_solid_signals

__all__ = [
    'collect_dry_duplicate_signals',
    'collect_semantic_clone_signals',
    'collect_shim_reexport_signals',
    'collect_solid_signals',
]
