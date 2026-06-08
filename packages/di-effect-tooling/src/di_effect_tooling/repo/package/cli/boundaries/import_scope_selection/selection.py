"""Package selection helpers for package import-contract checks.

Responsibility: resolve CLI path scopes into selected package records.
Usage: import from sibling package-boundary CLI modules only.
Boundary: selection only; reporting and cache flow live in the public entry module.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Sequence
from pathlib import Path
from typing import TypeVar

# ============================================================================
# Types and Constants
# ============================================================================

PackageRecordT = TypeVar('PackageRecordT')

# ============================================================================
# Public API
# ============================================================================


def resolve_package_records[PackageRecordT](
    root: Path,
    requested_paths: Sequence[str],
    *,
    collect_package_records: Callable[..., Sequence[PackageRecordT]],
    resolve_selected_package_records: Callable[..., Sequence[PackageRecordT]],
) -> Sequence[PackageRecordT]:
    """Return selected package records for one CLI invocation."""
    return resolve_selected_package_records(
        root,
        collect_package_records(root=root),
        [Path(item) for item in requested_paths],
    )
