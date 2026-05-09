"""Internal dependency-floor alignment checks for deployment metadata.

Responsibility: validate tracked internal dependency lower bounds against one release train.
Usage: import from sibling version-alignment modules or focused tests.
Boundary: internal dependency alignment only; package-version and build-manifest checks live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_stdlib.packaging.requirements import parse_requirement_name
from di_effect_tooling.repo.package.inventory.records import PackageRecord

from .release_train import collect_tracked_package_records
from .release_train import has_release_train_lower_bound
from .release_train import iter_dependency_entries

# ============================================================================
# Public API
# ============================================================================


def collect_internal_dependency_release_version_alignment_issues(
    root: Path,
    *,
    expected_version: str,
    package_records: Optional[Iterable[PackageRecord]] = None,
) -> List[str]:
    """Validate tracked internal dependency floors align with one expected release version."""
    records = (
        tuple(package_records)
        if package_records is not None
        else collect_tracked_package_records(root)
    )
    if not records:
        return []

    issues: List[str] = []
    for package in records:
        rel_path = package.pyproject_path.relative_to(root).as_posix()
        package_name = package.name.lower()
        for requirement, group in iter_dependency_entries(package):
            dependency_name = parse_requirement_name(requirement)
            if dependency_name is None or not dependency_name.startswith('di-effect-'):
                continue
            if dependency_name == package_name:
                continue
            try:
                aligned = has_release_train_lower_bound(requirement, expected_version)
            except ValueError as exc:
                message = f'{rel_path}: {exc}'
                raise ValueError(message) from exc
            if aligned:
                continue
            issues.append(
                f'{rel_path}: internal dependency {requirement!r} in {group} must declare >={expected_version} to match latest release notes version'
            )
    return issues
