"""Package build-target validation helpers.

Responsibility: orchestrate tracked Hatch build-target validation for package pyproject files.
Usage: import from package-owned CLI surfaces and focused repository policy tests.
Boundary: package metadata validation only; no CLI parsing or report emission.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.repo.package.inventory.records import PackageRecord
from di_effect_tooling.repo.package.metadata.build.issues import collect_sdist_target_issues
from di_effect_tooling.repo.package.metadata.build.issues import collect_wheel_target_issues
from di_effect_tooling.repo.package.metadata.build.policy import PackageBuildTargetsPolicy
from di_effect_tooling.repo.package.metadata.build.policy import load_package_build_targets_policy
from di_effect_tooling.repo.package.metadata.build.tables import resolve_package_build_target_tables

# ============================================================================
# Public API
# ============================================================================


def validate_package_build_targets(
    data: Dict[str, object],
    *,
    project_name: str,
    rel_path: str,
    policy: Optional[PackageBuildTargetsPolicy] = None,
) -> List[str]:
    """Return build-target issues for one package pyproject payload."""
    errors: List[str] = []
    build_targets_policy = policy or load_package_build_targets_policy()
    tables = resolve_package_build_target_tables(data, rel_path=rel_path, errors=errors)
    if tables is None:
        return errors

    module_name = project_name.replace('-', '_')
    errors.extend(
        collect_wheel_target_issues(
            tables,
            module_name=module_name,
            rel_path=rel_path,
            policy=build_targets_policy,
        )
    )
    errors.extend(
        collect_sdist_target_issues(
            tables,
            rel_path=rel_path,
            policy=build_targets_policy,
        )
    )
    return errors


def collect_package_build_target_issues(
    root: Path,
    packages: Sequence[PackageRecord],
    *,
    policy: Optional[PackageBuildTargetsPolicy] = None,
) -> List[str]:
    """Return build-target issues for one package selection."""
    build_targets_policy = policy or load_package_build_targets_policy()
    issues: List[str] = []
    for package in packages:
        rel_path = package.pyproject_path.relative_to(root).as_posix()
        issues.extend(
            validate_package_build_targets(
                package.data,
                project_name=package.name,
                rel_path=rel_path,
                policy=build_targets_policy,
            )
        )
    return issues
