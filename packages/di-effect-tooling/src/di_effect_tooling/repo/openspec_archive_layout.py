"""Compatibility surface for legacy OpenSpec archive-layout imports.

Responsibility: preserve the historical import path while routing to focused archive modules.
Usage: retained for backward-compatible imports and archived documentation references.
Boundary: lazy attribute resolution only; no archive scanning or mutation at import time.
"""

# ============================================================================
# Imports
# ============================================================================

from importlib import import_module
from typing import Any
from typing import Dict
from typing import List
from typing import Tuple

# ============================================================================
# Types and Constants
# ============================================================================

_COMPAT_EXPORTS: Dict[str, str] = {
    'LEGACY_ARCHIVE_CONTROL_NAMES': 'di_effect_tooling.repo._openspec_archive_common',
    'OPENSPEC_ARCHIVE_ROOT': 'di_effect_tooling.repo._openspec_archive_common',
    'apply_archive_cleanup': 'di_effect_tooling.repo.openspec_archive_cleanup',
    'apply_legacy_archive_normalization': 'di_effect_tooling.repo.openspec_archive_migration',
    'apply_noncanonical_archive_renames': 'di_effect_tooling.repo.openspec_archive_renames',
    'collect_archive_bucket_dirs': 'di_effect_tooling.repo.openspec_archive_inventory',
    'collect_archive_change_dirs': 'di_effect_tooling.repo.openspec_archive_inventory',
    'collect_canonical_archive_dirs': 'di_effect_tooling.repo.openspec_archive_inventory',
    'collect_legacy_archive_redirect_files': 'di_effect_tooling.repo.openspec_archive_inventory',
    'collect_legacy_flat_archive_files': 'di_effect_tooling.repo.openspec_archive_inventory',
    'collect_noncanonical_archive_dirs': 'di_effect_tooling.repo.openspec_archive_inventory',
    'plan_archive_reference_sync': 'di_effect_tooling.repo.openspec_archive_references',
    'plan_legacy_archive_normalization': 'di_effect_tooling.repo.openspec_archive_migration',
    'plan_legacy_archive_tasks_sync': 'di_effect_tooling.repo.openspec_archive_tasks',
    'plan_noncanonical_archive_renames': 'di_effect_tooling.repo.openspec_archive_renames',
    'render_legacy_archive_redirect': 'di_effect_tooling.repo.openspec_archive_migration',
    'render_legacy_archive_tasks': 'di_effect_tooling.repo.openspec_archive_tasks',
}


def __getattr__(name: str) -> Any:
    """Resolve legacy archive-layout imports lazily.

    Args:
        name (str): Requested attribute name.

    Returns:
        Any: Resolved compatibility export value.
    """
    return _resolve_compat_value(name)


def __dir__() -> List[str]:
    """Return the compatibility export list for interactive discovery.

    Returns:
        List[str]: Stable sorted export names.
    """
    return list(_compat_names())


# ============================================================================
# Private Helpers
# ============================================================================


def _compat_names() -> Tuple[str, ...]:
    """Return the stable tuple of supported compatibility exports.

    Returns:
        Tuple[str, ...]: Sorted compatibility export names.
    """
    return tuple(sorted(_COMPAT_EXPORTS))


def _resolve_compat_value(name: str) -> Any:
    """Resolve one compatibility export from its focused archive module.

    Args:
        name (str): Requested legacy export name.

    Returns:
        Any: Exported value resolved from the focused module.

    Raises:
        AttributeError: Raised when the requested name is not part of the compatibility surface.
    """
    module_name = _COMPAT_EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(name)
    module = import_module(module_name)
    return getattr(module, name)
