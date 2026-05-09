"""Release-train helpers for deployment version alignment.

Responsibility: resolve the active release version and reusable package/dependency traversal helpers.
Usage: import from sibling version-alignment modules only.
Boundary: reusable release-train support only; issue collection lives in focused modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_tooling.repo.package.inventory.dependencies import extract_package_dependencies
from di_effect_tooling.repo.package.inventory.dependencies import (
    extract_package_optional_dependencies,
)
from di_effect_tooling.repo.package.inventory.loading import collect_package_records_strict
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from di_effect_tooling.repo.package.metadata.deployment.release_docs.issues import (
    latest_release_version,
)

# ============================================================================
# Public API
# ============================================================================


def resolve_expected_release_version(
    root: Path,
    expected_version: Optional[str],
) -> Optional[str]:
    """Return explicit expected version or the latest release-notes version."""
    return expected_version or latest_release_version(root)


def collect_tracked_package_records(root: Path) -> Tuple[PackageRecord, ...]:
    """Return tracked package records as one reusable immutable collection."""
    return tuple(collect_package_records_strict(root))


def iter_dependency_entries(package: PackageRecord) -> Tuple[Tuple[str, str], ...]:
    """Return dependency entries paired with their declaring group label."""
    entries = [
        (requirement, 'dependencies') for requirement in extract_package_dependencies(package)
    ]
    for group_name, requirements in extract_package_optional_dependencies(package).items():
        for requirement in requirements:
            entries.append((requirement, f'extra:{group_name}'))
    return tuple(entries)


def has_release_train_lower_bound(requirement: str, expected_version: str) -> bool:
    """Return whether one requirement declares the required release-train lower bound."""
    try:
        from packaging.requirements import InvalidRequirement
        from packaging.requirements import Requirement
    except ImportError as exc:  # pragma: no cover - optional in minimal envs
        raise RuntimeError(
            'packaging is required to validate internal package dependency specifiers'
        ) from exc

    try:
        parsed = Requirement(requirement)
    except InvalidRequirement as exc:
        message = f'invalid dependency requirement {requirement!r}: {exc}'
        raise ValueError(message) from exc
    return any(
        spec.operator == '>=' and spec.version == expected_version for spec in parsed.specifier
    )
