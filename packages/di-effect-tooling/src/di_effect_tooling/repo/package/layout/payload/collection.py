"""Package-data payload issue collection.

Responsibility: collect package-data layout issues across selected packages and tracked repository scope.
Usage: import from package-owned CLI surfaces and focused repository policy tests.
Boundary: issue collection only; package selection and module-level checks live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set

import di_effect_tooling.repo.package.layout.payload.selection as payload_selection
from di_effect_tooling.git.commands.changes import git_changed_files
from di_effect_tooling.git.commands.files import git_ls_files
from di_effect_tooling.repo.package.inventory.records import PackageRecord
from di_effect_tooling.repo.package.layout.policy import PackageDataLayoutPolicy
from di_effect_tooling.repo.package.layout.policy import load_package_data_layout_policy

from .module_scan import _collect_module_payload_issues
from .wheel import _collect_package_data_wheel_include_issues

# ============================================================================
# Public API
# ============================================================================


def iter_package_records(
    root: Path,
    *,
    package_dirs: Optional[Set[Path]] = None,
) -> List[PackageRecord]:
    """Return tracked package records with concrete module roots."""
    return payload_selection.collect_package_records(root, package_dirs=package_dirs)


def resolve_manifest_package_dirs(root: Path) -> Optional[Set[Path]]:
    """Return package directories touched by the current manifest scope."""
    return payload_selection.resolve_manifest_package_dirs(
        root,
        packages_root=load_package_data_layout_policy().packages_root,
        changed_files_fn=git_changed_files,
    )


def collect_package_data_layout_issues(
    root: Path,
    *,
    packages: Optional[Sequence[PackageRecord]] = None,
) -> List[str]:
    """Return package data-layout issues under one repository root."""
    policy = load_package_data_layout_policy()
    selected_packages = list(packages) if packages is not None else iter_package_records(root)
    tracked = payload_selection.resolve_tracked_repo_relpaths(
        root,
        selected_packages,
        packages_root=policy.packages_root,
        ls_files_fn=git_ls_files,
    )
    return _collect_package_issues(
        selected_packages,
        root=root,
        tracked=tracked,
        policy=policy,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_package_issues(
    packages: Sequence[PackageRecord],
    *,
    root: Path,
    tracked: Optional[Set[str]],
    policy: PackageDataLayoutPolicy,
) -> List[str]:
    issues: List[str] = []
    for package in packages:
        issues.extend(
            _collect_module_payload_issues(
                package.module_path,
                root,
                tracked,
                policy=policy,
            )
        )
        issues.extend(
            _collect_package_data_wheel_include_issues(
                package,
                root,
                tracked,
                policy=policy,
            )
        )
    return sorted(set(issues))
