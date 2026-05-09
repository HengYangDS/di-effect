"""Version-bump model types for release documentation workflows.

Responsibility: define immutable payloads exchanged between version-bump planning,
dependency-alignment, and rendering kernels.
Usage: import from sibling version-bump modules only.
Boundary: type declarations only; no filesystem access or orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.package.inventory.records import PackageRecord

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _VersionEdit:
    """One pending version edit."""

    path: Path
    old_version: str
    new_version: str


@frozen
class _PackageUpdate:
    """One pending package update."""

    package: PackageRecord
    old_version: str
    new_version: str
    dependency_floor_updates: int
    pyproject_content: str
    requirements_content: Optional[str]


@frozen
class _DependencyAlignment:
    """One dependency-alignment result."""

    project: Dict[str, object]
    replacements: Tuple[Tuple[str, str], ...]
    total_updates: int
    dependencies_changed: bool
