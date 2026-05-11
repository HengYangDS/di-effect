"""Package-version alignment checks for deployment metadata.

Responsibility: validate tracked package `project.version` fields against one release train.
Usage: import from sibling version-alignment modules or focused tests.
Boundary: package-version issues only; dependency-floor and build-manifest checks live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import List
from typing import Optional

from di_effect_tooling.repo.package.inventory.records import PackageRecord

from .release_train import collect_tracked_package_records

# ============================================================================
# Public API
# ============================================================================


def collect_package_release_version_alignment_issues(
    root: Path,
    *,
    expected_version: str,
    package_records: Optional[Iterable[PackageRecord]] = None,
) -> List[str]:
    """Validate tracked package versions align with one expected release version."""
    records = (
        tuple(package_records)
        if package_records is not None
        else collect_tracked_package_records(root)
    )
    if not records:
        return []

    issues: List[str] = []
    for package in records:
        actual_version = package.project.get('version')
        if actual_version == expected_version:
            continue
        issues.append(
            f'{package.pyproject_path.relative_to(root).as_posix()}: project.version {actual_version!r} does not match latest release notes version {expected_version}'
        )
    return issues
