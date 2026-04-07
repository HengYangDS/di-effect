"""Compatibility wrapper for SSOT refactor signal collectors.

Prefer imports from ``scripts.maintenance.refactor_ssot_signals``.
"""

# ============================================================================
# Exports
# ============================================================================

from scripts.maintenance.refactor_ssot_signals import collect_ssot_shadow_signals
from scripts.maintenance.refactor_ssot_signals import markdown_primary_heading_key
from scripts.maintenance.refactor_ssot_signals import slugify_shadow_key

__all__ = [
    'collect_ssot_shadow_signals',
    'markdown_primary_heading_key',
    'slugify_shadow_key',
]
