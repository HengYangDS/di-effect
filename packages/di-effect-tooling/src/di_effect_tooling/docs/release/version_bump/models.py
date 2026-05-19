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

from di_effect_foundation.runtime.attrs import frozen
from di_effect_tooling.repo.package.inventory.records import PackageRecord

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _VersionEdit:
    path: Path
    old_version: str
    new_version: str


@frozen
class _PackageUpdate:
    package: PackageRecord
    old_version: str
    new_version: str
    dependency_floor_updates: int
    pyproject_content: str
    requirements_content: str | None


@frozen
class _DependencyAlignment:
    project: dict[str, object]
    replacements: tuple[tuple[str, str], ...]
    total_updates: int
    dependencies_changed: bool
