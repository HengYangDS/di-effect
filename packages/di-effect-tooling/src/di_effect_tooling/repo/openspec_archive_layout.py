"""Compatibility surface for legacy OpenSpec archive-layout imports.

Responsibility: preserve the historical import path while routing to focused archive modules.
Usage: retained for backward-compatible imports and archived documentation references.
Boundary: explicit compatibility re-exports only; no archive scanning or mutation at import time.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List

from di_effect_tooling.repo._openspec_archive_common import LEGACY_ARCHIVE_CONTROL_NAMES
from di_effect_tooling.repo._openspec_archive_common import OPENSPEC_ARCHIVE_ROOT
from di_effect_tooling.repo.openspec_archive_cleanup import apply_archive_cleanup
from di_effect_tooling.repo.openspec_archive_inventory import collect_archive_bucket_dirs
from di_effect_tooling.repo.openspec_archive_inventory import collect_archive_change_dirs
from di_effect_tooling.repo.openspec_archive_inventory import collect_canonical_archive_dirs
from di_effect_tooling.repo.openspec_archive_inventory import collect_legacy_archive_redirect_files
from di_effect_tooling.repo.openspec_archive_inventory import collect_legacy_flat_archive_files
from di_effect_tooling.repo.openspec_archive_inventory import collect_noncanonical_archive_dirs
from di_effect_tooling.repo.openspec_archive_migration import apply_legacy_archive_normalization
from di_effect_tooling.repo.openspec_archive_migration import plan_legacy_archive_normalization
from di_effect_tooling.repo.openspec_archive_migration import render_legacy_archive_redirect
from di_effect_tooling.repo.openspec_archive_references import plan_archive_reference_sync
from di_effect_tooling.repo.openspec_archive_renames import apply_noncanonical_archive_renames
from di_effect_tooling.repo.openspec_archive_renames import plan_noncanonical_archive_renames
from di_effect_tooling.repo.openspec_archive_tasks import plan_legacy_archive_tasks_sync
from di_effect_tooling.repo.openspec_archive_tasks import render_legacy_archive_tasks

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'LEGACY_ARCHIVE_CONTROL_NAMES',
    'OPENSPEC_ARCHIVE_ROOT',
    'apply_archive_cleanup',
    'apply_legacy_archive_normalization',
    'apply_noncanonical_archive_renames',
    'collect_archive_bucket_dirs',
    'collect_archive_change_dirs',
    'collect_canonical_archive_dirs',
    'collect_legacy_archive_redirect_files',
    'collect_legacy_flat_archive_files',
    'collect_noncanonical_archive_dirs',
    'plan_archive_reference_sync',
    'plan_legacy_archive_normalization',
    'plan_legacy_archive_tasks_sync',
    'plan_noncanonical_archive_renames',
    'render_legacy_archive_redirect',
    'render_legacy_archive_tasks',
]


def __dir__() -> List[str]:
    """Return the compatibility export list for interactive discovery.

    Returns:
        List[str]: Stable sorted export names.
    """
    return list(__all__)
