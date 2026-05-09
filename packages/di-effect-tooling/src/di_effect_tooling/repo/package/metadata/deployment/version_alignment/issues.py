"""Version-alignment issue composition for package deployment metadata.

Responsibility: orchestrate release-train alignment checks across package versions, dependency floors, and build manifests.
Usage: import from deployment contract composition or focused tests.
Boundary: orchestration only; concrete checks live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional

from .build_manifest import collect_build_manifest_release_version_alignment_issues
from .dependency_floors import collect_internal_dependency_release_version_alignment_issues
from .package_versions import collect_package_release_version_alignment_issues
from .release_train import collect_tracked_package_records
from .release_train import resolve_expected_release_version

# ============================================================================
# Public API
# ============================================================================


def collect_prepare_release_version_alignment_issues(
    root: Path,
    *,
    expected_version: Optional[str] = None,
) -> List[str]:
    """Collect release-train version checks that prepare workflows cannot repair."""
    active_version = resolve_expected_release_version(root, expected_version)
    if active_version is None:
        return []

    package_records = collect_tracked_package_records(root)
    issues = collect_package_release_version_alignment_issues(
        root,
        expected_version=active_version,
        package_records=package_records,
    )
    issues.extend(
        collect_internal_dependency_release_version_alignment_issues(
            root,
            expected_version=active_version,
            package_records=package_records,
        )
    )
    return issues


def collect_release_version_alignment_issues(
    root: Path,
    *,
    expected_version: Optional[str] = None,
) -> List[str]:
    """Collect full release-train version alignment issues, including build manifests."""
    active_version = resolve_expected_release_version(root, expected_version)
    if active_version is None:
        return []

    issues = collect_prepare_release_version_alignment_issues(
        root,
        expected_version=active_version,
    )
    issues.extend(
        collect_build_manifest_release_version_alignment_issues(
            root,
            expected_version=active_version,
        )
    )
    return issues
