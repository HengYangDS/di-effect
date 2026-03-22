"""Batch changed Python targets by package for hook runners.

Responsibility: Provide stable target batching for repo-local type/doc runners.
Usage: Import ``batch_python_targets_by_package`` and pass repo-relative targets.
Boundary: Pure string/path grouping only; no filesystem, process, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import PurePosixPath
from typing import List
from typing import Optional
from typing import Sequence

# ============================================================================
# Exports
# ============================================================================

__all__ = ['batch_python_targets_by_package']

# ============================================================================
# Types and Constants
# ============================================================================

_PACKAGE_KEY_MIN_PARTS = 2
_PACKAGE_ROOT = 'packages'

# ============================================================================
# Public API
# ============================================================================


def batch_python_targets_by_package(targets: Sequence[str]) -> List[List[str]]:
    """Return stable target batches grouped by ``packages/<name>`` when possible.

    Args:
        targets (Sequence[str]): Repo-relative Python targets to batch.

    Returns:
        List[List[str]]: Stable target batches grouped by package when possible.
    """
    buckets: List[List[str]] = []
    package_indexes = {}
    misc_targets: List[str] = []
    seen = set()
    for raw in targets:
        target = str(raw or '').strip().replace('\\', '/')
        if not target or target in seen:
            continue
        seen.add(target)
        package_key = _package_key(target)
        if package_key is None:
            misc_targets.append(target)
            continue
        bucket_index = package_indexes.get(package_key)
        if bucket_index is None:
            bucket_index = len(buckets)
            package_indexes[package_key] = bucket_index
            buckets.append([])
        buckets[bucket_index].append(target)
    if misc_targets:
        buckets.append(misc_targets)
    return [batch for batch in buckets if batch]


# ============================================================================
# Private Helpers
# ============================================================================


def _package_key(target: str) -> Optional[str]:
    """Return the stable package key for one repo-relative target.

    Args:
        target (str): Repo-relative Python target candidate.

    Returns:
        Optional[str]: ``packages/<name>`` when the target is package-scoped, else ``None``.
    """
    parts = PurePosixPath(target).parts
    if len(parts) < _PACKAGE_KEY_MIN_PARTS or parts[0] != _PACKAGE_ROOT:
        return None
    return '/'.join(parts[:_PACKAGE_KEY_MIN_PARTS])
